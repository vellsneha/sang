from test_app import do_import
from test_bot import say

from app.bot import ai
from app.shop import ai as shop_ai
from app.shop import match


def named(db_client, name):
    return [p["id"] for p in db_client.get("/api/products", params={"search": name}).json()["items"]]


def test_a_loose_request_uses_the_products_sarvam_picks(owner, monkeypatch):
    do_import(owner)
    say(owner, "sugar 1kg 50")  # a poster waiting
    monkeypatch.setattr(match, "available", lambda: True)
    monkeypatch.setattr(ai, "understand", lambda message, who: ai.Wish("toor dal", "", None, "", "", ""))
    picked = {}

    def choose(db, store_id, message, items):
        picked["said"] = message
        from sqlalchemy import select

        from app.db.models_core import Product
        return [[db.scalar(select(Product.id).where(Product.store_id == store_id, Product.name.ilike("%toor%")))]]

    monkeypatch.setattr(match, "choose", choose)
    reply = say(owner, "that yellow dal for sambar, put it up at 1")[0]["text"]
    assert "TOOR" in reply.upper() and "PRICEA" in picked["said"], (reply, picked)


def test_choose_sends_names_but_no_prices(owner, monkeypatch):
    do_import(owner)
    sent = {}

    def fake(url, body, header, key):
        sent.update(body)
        return {"choices": [{"message": {"content": '{"picks":[[1]]}'}}]}

    class Row:
        id, name, pack_size, sold_by = 7, "SUGAR", "1 kg", "piece"

    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setattr(shop_ai, "_ask", fake)
    monkeypatch.setattr(match, "shortlist", lambda db, store, name, size="", only=(): [Row()])
    assert match.choose(None, 1, "cheeni please", [("sugar", "")]) == [[7]]
    text = sent["messages"][1]["content"]
    assert "1. SUGAR 1 kg" in text and "MRP" not in text and "₹" not in text
