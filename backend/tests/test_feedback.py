from fastapi.testclient import TestClient
from sqlalchemy import select
from test_app import do_import
from test_shop import say

from app.bot import kapso
from app.db.core import Session
from app.db.models_core import User
from app.shop import feedback, service, web


def test_a_customer_message_reaches_the_owner(owner, other, monkeypatch):
    do_import(owner)
    told = []
    monkeypatch.setattr(feedback, "tell_owner", lambda text, store_id=0: told.append(text))
    monkeypatch.setattr(web, "_own_phone", lambda *a: None)
    feedback._recent.clear()
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    client, link = TestClient(web.app), web.token(store, "test-wa-1")
    assert client.post(f"/s/{link}/feedback", json={"message": "  "}).status_code == 422
    assert client.post(f"/s/{link}/feedback", json={"message": "Rice was late"}).status_code == 204

    service._chats.clear()
    say(owner, "complaint")
    assert "has your message" in say(owner, "Please stock more jaggery")["text"]
    say(owner, "feedback")
    say(owner, "cancel")

    notes = owner.get("/api/feedback").json()
    assert [n["message"] for n in notes] == ["Please stock more jaggery", "Rice was late"]
    assert len(told) == 2 and other.get("/api/feedback").json() == []
    assert other.post(f"/api/feedback/{notes[0]['id']}/done").status_code == 404
    assert owner.post(f"/api/feedback/{notes[0]['id']}/done").status_code == 200

    for _ in range(feedback.PER_HOUR):
        client.post(f"/s/{link}/feedback", json={"message": "again"})
    assert client.post(f"/s/{link}/feedback", json={"message": "again"}).status_code == 429


def test_whatsapp_messages_carry_a_feedback_button():
    plain = kapso.with_feedback([{"type": "text", "text": "Order sent"}])
    assert [b["id"] for b in plain[0]["buttons"]] == ["feedback"]
    menu = kapso.with_feedback([service._menu()])
    assert len(menu) == 2 and menu[1]["buttons"][0]["id"] == "feedback"
    full = {"type": "buttons", "text": "How many?", "buttons": [{"id": f"q:{n}", "title": n} for n in "123"]}
    assert kapso.with_feedback([full]) == [full]
