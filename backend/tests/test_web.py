import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

from fastapi.testclient import TestClient
from sqlalchemy import select
from test_app import do_import

from app.bot import kapso
from app.db.core import Session
from app.db.models_core import User
from app.shop import web


def test_the_page_needs_a_link_and_takes_one_order(owner, monkeypatch):
    do_import(owner)
    told = []

    def tell(customer, message):
        told.append(message)
        return True

    monkeypatch.setattr(web, "tell", tell)
    monkeypatch.setattr(web, "_chat_number", ["15550001111"])
    web._orders.clear()
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    client, good = TestClient(web.app, base_url="https://testserver"), web.token(store, "test-wa-1")
    assert client.get("/s/nonsense.0/shop").status_code == 404
    assert client.get(f"/s/{web.token(store, 'x', now=1)}/shop").status_code == 410
    assert client.get(f"/s/{good}").status_code == 200
    # Nothing personal before the link is taken, and only the first browser can take it.
    friend = TestClient(web.app, base_url="https://testserver")
    assert client.get(f"/s/{good}/shop").status_code == 401
    assert client.post(f"/s/{good}/open").status_code == 204
    assert client.post(f"/s/{good}/open").status_code == 204  # opening it again is fine
    refused = friend.post(f"/s/{good}/open")
    assert refused.status_code == 401 and refused.headers["x-chat"] == "https://wa.me/15550001111?text=hi"
    assert friend.get(f"/s/{good}/shop").status_code == 401
    assert friend.get(f"/s/{good}/orders").status_code == 401
    forwarded = {"name": "Friend", "items": [{"id": 1, "qty": "1"}]}
    assert friend.post(f"/s/{good}/order", json=forwarded).status_code == 401
    # A later link opened on the known phone is taken too.
    later = web.token(store, "test-wa-1", now=time.time() + 5)
    assert client.post(f"/s/{later}/open").status_code == 204
    assert friend.post(f"/s/{later}/open").status_code == 401
    # Telegram links open only for the person Telegram names.
    monkeypatch.setattr(web, "_bot_name", ["shop_bot"])
    refused = friend.post(f"/s/{web.token(store, 'tg-7')}/open")
    assert refused.headers["x-chat"] == "https://t.me/shop_bot?start=shop"
    categories = client.get(f"/s/{good}/shop").json()["categories"]
    assert categories and all("image" in c for c in categories)
    items = client.get(f"/s/{good}/products", params={"q": "sugar"}).json()["items"]
    assert items and "cost" not in str(items)
    basket = {"name": "Asha", "items": [{"id": items[0]["id"], "qty": "2"}]}
    assert client.post(f"/s/{good}/order", json={**basket, "items": [{"id": 999999, "qty": "1"}]}).status_code == 422
    odd = {**basket, "items": [{"id": items[0]["id"], "qty": "NaN"}]}
    assert client.post(f"/s/{good}/order", json=odd).status_code == 422
    sent = client.post(f"/s/{good}/order", json=basket)
    assert sent.status_code == 201 and sent.json()["back"] == "whatsapp://send?phone=15550001111"
    orders = owner.get("/api/orders").json()
    assert len(told) == 1 and "Asha" in str(orders)

    number = orders[0]["id"]
    mine = client.get(f"/s/{good}/orders").json()["orders"]
    assert [o["id"] for o in mine] == [number] and mine[0]["status"] == "new" and mine[0]["lines"]
    # Confirmed for one customer only.
    assert client.get(f"/s/{web.token(store, 'test-wa-2')}/orders").status_code == 401
    assert client.get("/s/nonsense.0/orders").status_code == 404
    assert owner.post(f"/api/orders/{number}/status", json={"status": "accepted"}).status_code == 200
    assert client.get(f"/s/{good}/shop").json()["order"]["id"] == number
    for _ in range(2):
        assert f"Added to your order #{number}" in client.post(f"/s/{good}/order", json=basket).json()["message"]
    orders = owner.get("/api/orders").json()
    assert len(orders) == 1 and orders[0]["status"] == "new"
    assert [(line["qty"], line["added"]) for line in orders[0]["lines"]] == [("2", False), ("4", True)]

    for step in ("accepted", "ready", "collected"):
        assert owner.post(f"/api/orders/{number}/status", json={"status": step}).status_code == 200
    assert client.get(f"/s/{good}/shop").json()["order"] is None
    client.post(f"/s/{good}/order", json=basket)
    assert len(owner.get("/api/orders").json()) == 2


def test_telegram_vouches_only_for_the_person_who_opened(monkeypatch):
    monkeypatch.setenv("TELEGRAM_SHOP_BOT_TOKEN", "1:test")

    def note(person, when):
        fields = {"auth_date": str(int(when)), "user": json.dumps({"id": person})}
        secret = hmac.new(b"WebAppData", b"1:test", hashlib.sha256).digest()
        said = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
        return urlencode({**fields, "hash": hmac.new(secret, said.encode(), hashlib.sha256).hexdigest()})

    assert web._telegram_says(note(7, time.time()), "tg-7")
    assert not web._telegram_says(note(8, time.time()), "tg-7")  # a friend with the forwarded link
    assert not web._telegram_says(note(7, 1), "tg-7")  # old
    assert not web._telegram_says(note(7, time.time()).replace("hash=", "hash=0"), "tg-7")
    assert not web._telegram_says(note(7, time.time()), "test-wa-7")


def test_browse_opens_the_page_on_whatsapp(monkeypatch):
    monkeypatch.setenv("SHOP_PUBLIC_URL", "https://shop.example")
    assert web.link(1, "test-wa-1").startswith("https://shop.example/s/")
    kind, content = kapso.message_for({"type": "link", "text": "Pick", "url": "https://shop.example/s/t"})
    assert kind == "interactive" and content["action"]["parameters"]["url"].endswith("/s/t")


def test_either_shape_of_temporary_address_is_found(monkeypatch, tmp_path):
    monkeypatch.delenv("SHOP_PUBLIC_URL", raising=False)
    monkeypatch.setattr(web.config, "VAR_DIR", tmp_path)
    monkeypatch.setattr(web, "_answers", lambda url: True)
    (tmp_path / "tools").mkdir()
    for url in ("https://a-b.trycloudflare.com", "https://a-b.z1.trycloudflare.com"):
        (tmp_path / "tools" / "shop-tunnel.log").write_text(f"https://api.trycloudflare.com |  {url}  |")
        assert web.public_url() == url
