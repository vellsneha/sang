import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient
from test_app import do_import

from app.bot import service, webhook, whatsapp

OWNER = "919000000001"


@pytest.fixture
def meta(monkeypatch):
    for name, value in (("APP_SECRET", "s3cret"), ("VERIFY_TOKEN", "check"), ("OWNER_NUMBER", "+91 90000 00001"),
                        ("OWNER_EMAIL", "owner@t.local")):
        monkeypatch.setenv(f"WHATSAPP_{name}", value)
    sent = []
    monkeypatch.setattr(whatsapp, "send",
                        lambda to, kind, content: sent.append((to, kind, content)) or f"wamid{len(sent)}")
    monkeypatch.setattr(whatsapp, "upload", lambda path: path.suffix)
    webhook._seen.clear()
    return sent


def deliver(text, sender=OWNER, id="m1", secret="s3cret", replied_to=""):
    body = json.dumps({"entry": [{"changes": [{"value": {"messages": [
        {"from": sender, "id": id, "type": "text", "text": {"body": text},
         **({"context": {"id": replied_to}} if replied_to else {})}]}}]}]}).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return TestClient(webhook.app).post("/webhook", content=body, headers={"x-hub-signature-256": signature})


def test_setup_check_needs_the_right_token(meta):
    query = {"hub.mode": "subscribe", "hub.challenge": "123", "hub.verify_token": "check"}
    assert TestClient(webhook.app).get("/webhook", params=query).text == "123"
    assert TestClient(webhook.app).get("/webhook", params={**query, "hub.verify_token": "x"}).status_code == 403


def test_unsigned_and_strangers_get_nothing(owner, meta):
    do_import(owner)
    assert deliver("sugar 50", secret="wrong").status_code == 403
    assert deliver("sugar 50", sender="919999999999").status_code == 200
    assert meta == []


def test_owner_gets_one_reply_then_image_and_sticker(owner, meta):
    do_import(owner)
    deliver("sugar 1kg 50")
    deliver("sugar 1kg 50")  # Meta delivering the same message again
    assert len(meta) == 1 and "Reply YES" in meta[0][2]["body"]
    deliver("yes", id="m2")
    assert [kind for _, kind, _ in meta[1:]] == ["text", "image", "sticker"]
    assert meta[2][2] == {"id": ".png"} and meta[3][2] == {"id": ".webp"}


def test_replying_to_a_poster_on_whatsapp_edits_that_one(owner, meta):
    do_import(owner)
    deliver("sugar 1kg 50")
    deliver("yes", id="m2")  # the image goes out as wamid3
    deliver("toor dal 140", id="m3")
    deliver("yes", id="m4")
    del meta[:]
    deliver("another header", id="m5", replied_to="wamid3")
    assert [kind for _, kind, _ in meta] == ["text", "image", "sticker"]
    assert service._last[1]["offer"] == min(o["id"] for o in owner.get("/api/offers").json())


def test_the_public_service_has_no_login_or_data():
    client = TestClient(webhook.app)
    assert client.get("/api/products").status_code == 404
    assert client.post("/api/auth/login", json={}).status_code == 404
