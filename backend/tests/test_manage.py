import time
from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from test_app import do_import
from test_shop import say

from app.bot import kapso, telegram
from app.db.core import Session
from app.db.models_core import User
from app.shop import feedback, manage, service, web

if not any(getattr(r, "path", "").startswith("/o/") for r in web.app.routes):
    web.app.include_router(manage.router)


def browser():
    return TestClient(web.app, base_url="https://testserver")


def test_only_the_owner_changes_products_and_offers(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    mine, other = browser(), browser()
    good = f"/o/{manage.token(store, 'wa-1')}"
    assert mine.get(f"{good}/products").status_code == 401  # not opened yet
    assert mine.post(f"/o/{web.token(store, 'wa-1')}/open").status_code == 404  # a customer's link
    old = manage.token(store, "wa-1", now=time.time() - manage.OPEN_WITHIN - 1)
    assert other.post(f"/o/{old}/open").status_code == 401
    assert mine.post(f"{good}/open").status_code == 204
    assert other.post(f"{good}/open").status_code == 401 and other.get(f"{good}/products").status_code == 401

    item = mine.get(f"{good}/products", params={"q": "sugar"}).json()["items"][0]
    one = f"{good}/products/{item['id']}"
    until = str(date.today() + timedelta(days=3))
    low = str(int(float(item["mrp"])) - 1)
    offer = {"price": low, "until": until, "checked": True}
    assert other.post(f"{one}/offer", json=offer).status_code == 401
    assert mine.post(f"{one}/offer", json={**offer, "checked": False}).status_code == 422
    assert mine.post(f"{one}/offer", json={**offer, "price": "99999"}).status_code == 422
    assert mine.post(f"{one}/offer", json=offer).json()["offer"]["price"].startswith(low)
    assert [i["id"] for i in mine.get(f"{good}/products", params={"view": "offers"}).json()["items"]] == [item["id"]]

    details = {k: item[k] for k in ("name", "brand", "pack_size", "sold_by", "category_id", "mrp", "is_active")}
    assert mine.put(one, json={**details, "mrp": "1"}).status_code == 422  # below the live offer
    assert mine.delete(f"{one}/offer").json()["offer"] is None
    saved = mine.put(one, json={**details, "name": "SUGAR FINE", "is_active": False}).json()
    assert saved["name"] == "SUGAR FINE" and saved["is_active"] is False
    assert mine.get(f"{good}/products", params={"view": "hidden"}).json()["items"][0]["id"] == item["id"]


def test_the_chat_offers_the_page_to_the_owner_alone(monkeypatch):
    monkeypatch.setattr(web, "public_url", lambda: "https://shop.example")
    reply = manage.reply(1, "wa-1")
    assert kapso.message_for(reply)[1]["action"]["parameters"]["display_text"] == "Manage store"
    monkeypatch.setenv("TELEGRAM_OWNER_ID", "7")
    monkeypatch.setenv("TELEGRAM_POSTER_IDS", "8")
    monkeypatch.setattr(telegram, "_bot", "poster")
    monkeypatch.setenv("TELEGRAM_OWNER_EMAIL", "owner@t.local")
    assert telegram.answer(1, 7, "manage")[0]["url"].startswith("https://shop.example/o/")
    assert "Only the store owner" in telegram.answer(1, 8, "manage")[0]["text"]


def test_the_owner_receives_and_handles_orders(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    told = []
    monkeypatch.setattr(feedback, "tell_owner", lambda text, store_id=0: told.append(text))
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    service._chats.clear()
    for words in ("sugar", "1", "place", "Ravi", "9876543210", "confirm"):
        say(owner, words)
    assert told[0].startswith("New order #") and "Ravi" in told[0]

    sent = []
    monkeypatch.setattr(web, "tell", lambda customer, text, buttons=(): sent.append(text))
    assert "SUGAR 1 kg: 1" in told[0] and "Total:" in told[0]  # each item and the total, for the owner
    assert service.priced("SUGAR 1 kg", Decimal(2), "pack", Decimal(60)) == "SUGAR 1 kg: 2 × ₹60 = ₹120"
    assert "you save ₹30" in service.priced("SUGAR 1 kg", Decimal(2), "pack", Decimal(45), Decimal(60))
    assert "save" not in service.priced("SUGAR 1 kg", Decimal(2), "pack", Decimal(60), Decimal(60))
    assert service.priced("RICE", Decimal("1.5"), "kg", Decimal(70)) == "RICE: 1.5 kg × ₹70 = ₹105"
    mine, good = browser(), f"/o/{manage.token(store, 'wa-orders')}"
    assert browser().get(f"{good}/orders").status_code == 401
    assert mine.post(f"{good}/open").status_code == 204
    order = mine.get(f"{good}/orders").json()["waiting"][0]
    change = f"{good}/orders/{order['id']}/status"
    assert browser().post(change, json={"status": "accepted"}).status_code == 401
    assert mine.post(change, json={"status": "collected"}).status_code == 409  # not ready yet
    for status in ("accepted", "ready", "collected"):
        assert mine.post(change, json={"status": status}).status_code == 200
    assert "accepted" in sent[0] and "ready for pickup" in sent[1] and "collected and paid" in sent[2]
    assert "Total:" in sent[1]
    found = mine.get(f"{good}/orders").json()
    assert not found["waiting"] and found["done"][0]["status"] == "collected"


def test_an_item_the_store_does_not_have(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    told, sent = [], []
    monkeypatch.setattr(feedback, "tell_owner", lambda text, store_id=0: told.append(text))
    monkeypatch.setattr(web, "tell", lambda customer, text, buttons=(): sent.append((text, buttons)) or True)
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    service._chats.clear()
    for words in ("sugar", "1", "place", "Ravi", "9876543210", "confirm"):
        say(owner, words)
    mine, good = browser(), f"/o/{manage.token(store, 'wa-missing')}"
    assert mine.post(f"{good}/open").status_code == 204
    order = mine.get(f"{good}/orders").json()["waiting"][0]
    line = order["lines"][0]
    one = f"{good}/orders/{order['id']}/lines/{line['id']}"
    assert browser().post(one, json={"missing": True}).status_code == 401
    asked = mine.post(one, json={"missing": True}).json()
    assert asked["lines"][0]["missing"] and asked["total"] == "0" and "ready" not in asked["next"]
    assert "not available" in sent[-1][0] and [title for _, title in sent[-1][1]] == ["Choose another", "Cancel order"]
    swap, cancel = (button for button, _ in sent[-1][1])

    say(owner, swap)  # then something else is picked, as if it were being ordered
    say(owner, "toor dal")
    reply = say(owner, "1")
    assert "Replaced SUGAR" in reply["text"] and "replaced SUGAR" in told[-1]
    lines = mine.get(f"{good}/orders").json()["waiting"][0]["lines"]
    assert len(lines) == 1 and "DAL" in lines[0]["name"] and not lines[0]["missing"]
    assert "already been updated" in say(owner, cancel)["text"]

    again = f"{good}/orders/{order['id']}/lines/{lines[0]['id']}"
    assert mine.post(again, json={"missing": True}).status_code == 200
    assert "cancelled" in say(owner, f"gone:remove:{lines[0]['id']}")["text"]
    assert mine.get(f"{good}/orders").json()["done"][0]["status"] == "rejected"


def test_the_owner_deletes_a_product(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    mine, good = browser(), f"/o/{manage.token(store, 'wa-9')}"
    assert mine.post(f"{good}/open").status_code == 204
    item = mine.get(f"{good}/products", params={"q": "sugar"}).json()["items"][0]
    one = f"{good}/products/{item['id']}"
    offer = {"price": "1", "until": str(date.today() + timedelta(days=3)), "checked": True}
    assert mine.post(f"{one}/offer", json=offer).status_code == 200
    assert browser().delete(one).status_code == 401
    assert mine.delete(one).status_code == 204
    for view in ("", "hidden", "offers"):
        found = mine.get(f"{good}/products", params={"view": view}).json()["items"]
        assert item["id"] not in [i["id"] for i in found]
    assert item["id"] not in [p["id"] for p in owner.get("/api/products?q=sugar").json()["items"]]
    assert all(o["product_ref"] != item["id"] or o.get("revoked_at") for o in owner.get("/api/offers").json())
    body = {k: item[k] for k in ("name", "brand", "pack_size", "sold_by", "category_id", "mrp")}
    assert mine.put(one, json={**body, "is_active": True}).status_code == 404  # it cannot be brought back by saving
    assert mine.post(f"{one}/offer", json=offer).status_code == 422
