import hashlib
import hmac
import json
import time
from decimal import Decimal
from urllib.parse import urlencode

from fastapi.testclient import TestClient
from sqlalchemy import select
from test_app import do_import

from app.bot import kapso, telegram
from app.db.core import Session
from app.db.models_core import OrderLine, User
from app.shop import web


def test_the_page_needs_a_link_and_takes_one_order(owner, monkeypatch):
    do_import(owner)
    told = []

    def tell(customer, message, buttons=()):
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
    forwarded = {"name": "Friend", "phone": "9876543210", "items": [{"id": 1, "qty": "1"}]}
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
    basket = {"name": "Asha", "phone": "98765 43210", "items": [{"id": items[0]["id"], "qty": "2"}]}
    assert client.post(f"/s/{good}/order", json={**basket, "items": [{"id": 999999, "qty": "1"}]}).status_code == 422
    odd = {**basket, "items": [{"id": items[0]["id"], "qty": "NaN"}]}
    assert client.post(f"/s/{good}/order", json=odd).status_code == 422
    for missing in ({"phone": "1234567890"}, {"name": "  "}):
        assert client.post(f"/s/{good}/order", json={**basket, **missing}).status_code == 422
    nameless = {k: v for k, v in basket.items() if k != "phone"}
    assert client.post(f"/s/{good}/order", json=nameless).status_code == 422
    sent = client.post(f"/s/{good}/order", json=basket)
    assert sent.status_code == 201 and sent.json()["back"] == "whatsapp://send?phone=15550001111"
    orders = owner.get("/api/orders").json()
    assert len(told) == 1 and "Asha" in str(orders)

    number = orders[0]["id"]
    assert orders[0]["saved"] == "0.00"  # nothing below MRP, so no savings are claimed
    with Session() as db:  # as if the item had been sold under MRP
        line = db.scalar(select(OrderLine).where(OrderLine.order_id == number))
        line.unit_price, line.mrp = Decimal(40), Decimal(45)
        db.commit()
    shown = client.get(f"/s/{good}/orders").json()["orders"][0]
    assert shown["saved"] == "₹10" and shown["lines"][0]["mrp"] == "₹45"
    assert owner.get("/api/orders").json()[0]["saved"] == "10.00"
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

    # An item the store does not have is answered from My orders, by its customer only.
    gone = orders[0]["lines"][0]["id"]
    assert owner.post(f"/api/orders/{number}/lines/{gone}", json={"missing": True}).status_code == 200
    assert client.get(f"/s/{good}/orders").json()["orders"][0]["lines"][0]["missing"]
    assert owner.post(f"/api/orders/{number}/status", json={"status": "accepted"}).status_code == 200
    assert owner.post(f"/api/orders/{number}/status", json={"status": "ready"}).status_code == 409
    swap = {"line": gone, "choice": "swap", "product": items[0]["id"], "qty": "1"}
    stranger = f"/s/{web.token(store, 'test-wa-2')}/line"
    assert client.post(stranger, json=swap).status_code == 401
    assert "Replaced" in client.post(f"/s/{good}/line", json=swap).json()["message"]
    assert client.post(f"/s/{good}/line", json=swap).status_code == 409
    assert not any(line["missing"] for line in owner.get("/api/orders").json()[0]["lines"])

    for step in ("ready", "collected"):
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


def test_the_shop_button_opens_this_persons_own_shop(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_SHOP_BOT_TOKEN", "1:test")
    monkeypatch.setenv("TELEGRAM_OWNER_EMAIL", "owner@t.local")
    monkeypatch.setenv("TELEGRAM_OPEN_SHOP", "true")
    monkeypatch.setenv("TELEGRAM_OWNER_ID", "111")
    monkeypatch.setenv("SHOP_PUBLIC_URL", "https://shop.example")
    fields = {"auth_date": str(int(time.time())), "user": json.dumps({"id": 7})}
    secret = hmac.new(b"WebAppData", b"1:test", hashlib.sha256).digest()
    said = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    signed = urlencode({**fields, "hash": hmac.new(secret, said.encode(), hashlib.sha256).hexdigest()})

    client = TestClient(web.app, base_url="https://testserver")
    assert "Opening the shop" in client.get("/s/menu").text
    assert client.post("/s/menu/enter", json={"data": signed.replace("hash=", "hash=0")}).status_code == 401
    path = client.post("/s/menu/enter", json={"data": signed}).json()["path"]
    assert client.get(f"{path}/shop", headers={"x-telegram-data": signed}).status_code == 200

    sent = []
    monkeypatch.setattr(telegram, "_bot", "shop")
    monkeypatch.setattr(telegram, "_call", lambda method, data, *a, **k: sent.append((method, data)))
    telegram._send(7, {"type": "buttons", "text": "Hello", "buttons": [{"id": "browse", "title": "Browse items"},
                                                                     {"id": "cart", "title": "My cart"}]})
    browse, cart = (row[0] for row in sent[0][1]["reply_markup"]["inline_keyboard"])
    assert browse["web_app"]["url"] == "https://shop.example/s/menu" and cart["callback_data"] == "cart"
    telegram.show_shop_button()
    assert sent[-1][0] == "setChatMenuButton"


def test_an_old_link_still_opens_on_the_same_phone(owner):
    do_import(owner)
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
    client = TestClient(web.app, base_url="https://testserver")
    old = web.token(store, "test-wa-9", now=time.time() - web.LASTS - 60)
    stranger = client.get(f"/s/{old}", follow_redirects=False)
    assert stranger.status_code == 410 and "This link is old" in stranger.text
    assert client.post(f"/s/{web.token(store, 'test-wa-9')}/open").status_code == 204  # this phone is now known
    again = client.get(f"/s/{old}", follow_redirects=False)
    assert again.status_code == 303 and client.get(again.headers["location"]).status_code == 200
