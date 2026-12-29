import json

from test_app import do_import
from test_bot import say

from app.bot import reader, service
from app.shop import ai as shop_ai
from app.shop import match


def fake_ai(monkeypatch, *answers):
    """Sarvam answers these in turn; returns what it was sent."""
    sent, queue = [], list(answers)

    def ask(url, body, header, key):
        sent.append(json.loads(body["messages"][1]["content"]))
        return {"choices": [{"message": {"content": json.dumps(queue.pop(0))}}]}

    monkeypatch.setenv("SARVAM_API_KEY", "test")
    monkeypatch.setattr(shop_ai, "_ask", ask)
    monkeypatch.setattr(match, "available", lambda: False)
    return sent


def items(*names):
    return [{"name": name, "size": size} for name, size in names]


def pick_all(owner, replies):
    while "Reply with the number" in replies[-1]["text"]:
        replies = say(owner, "1")
    return replies[-1]["text"]


def test_a_discount_is_worked_out_from_the_mrp(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, {"action": "new", "items": items(("sugar", "1kg"), ("toor dal", "1kg")),
                          "all": {"percent_off": 10}})
    summary = pick_all(owner, say(owner, "sugar and toor dal everything on 10% off"))
    chat = next(iter(service._chats.values()))
    assert chat["prices"] == [int(mrp * 9 / 10) for mrp in chat["mrps"]], summary
    assert "Reply YES" in summary and "% off" in summary
    assert [r["type"] for r in say(owner, "yes")] == ["text", "image"]


def test_a_correction_changes_the_waiting_list_and_keeps_every_item(owner, monkeypatch):
    do_import(owner)
    sent = fake_ai(monkeypatch,
                   {"action": "new", "items": items(("sugar", "1kg"), ("toor dal", "1kg")), "all": {"price": 1}},
                   {"action": "update", "all": {"percent_off": 10}})
    pick_all(owner, say(owner, "sugar and toor dal 10% off"))
    reply = say(owner, "10% off from the mrp not 10 res")[-1]["text"]
    assert "SUGAR" in reply and "TOOR" in reply and "Reply YES" in reply, reply
    context = sent[1]
    assert context["earlier"] == ["sugar and toor dal 10% off"] and len(context["waiting"]) == 2
    assert "Reply YES" in context["question"]
    everything = json.dumps(context)
    assert "MRP" not in everything and "₹" not in everything and "mrp\":" not in everything
    assert owner.get("/api/offers").json() == []


def test_a_later_price_survives_the_earlier_discount_being_repeated(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch,
            {"action": "new", "items": items(("sugar", "1kg"), ("toor dal", "1kg")), "all": {"percent_off": 10}},
            {"action": "update", "items": [{"n": 1, "price": 2}], "all": {"percent_off": 10}},
            {"action": "update", "design": "christmas", "all": {"percent_off": 10}})
    pick_all(owner, say(owner, "sugar toor dal 10% off"))
    say(owner, "sugar at 2")
    say(owner, "make it christmas")
    assert next(iter(service._chats.values()))["prices"][0] == 2


def test_one_item_can_be_removed(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch,
            {"action": "new", "items": items(("sugar", "1kg"), ("toor dal", "1kg")), "all": {"percent_off": 10}},
            {"action": "update", "items": [{"n": 1, "remove": True}]})
    pick_all(owner, say(owner, "sugar toor dal 10% off"))
    reply = say(owner, "leave out the sugar")[-1]["text"]
    assert "TOOR" in reply and "SUGAR" not in reply, reply


def test_a_word_of_approval_is_not_a_yes(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, {"action": "new", "items": items(("sugar", "1kg")), "all": {"percent_off": 10}},
            {"action": "approve"})
    pick_all(owner, say(owner, "sugar 10% off"))
    assert "Reply YES" in say(owner, "looks great go ahead")[0]["text"]
    assert owner.get("/api/offers").json() == []


def test_phone_numbers_go_but_prices_stay():
    said = reader.clean("46 50 120 900 and call 98765 43210, sugar ₹50")
    assert "46 50 120 900" in said and "₹50" in said and "43210" not in said


def test_naming_another_item_never_redraws_the_last_one(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch,
            {"action": "new", "items": [{"name": "sugar", "size": "1kg", "price": 50}]},
            # The AI reading a new item as an edit of the finished sugar poster.
            {"action": "update", "items": [{"n": 1, "name": "toor dal", "price": 2}]})
    say(owner, "sugar 1kg 50")
    say(owner, "yes")
    summary = pick_all(owner, say(owner, "now toor dal 2"))
    assert "TOOR" in summary and "SUGAR" not in summary, summary


def test_an_item_can_still_be_added_to_the_last_poster(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch,
            {"action": "new", "items": [{"name": "sugar", "size": "1kg", "price": 50}]},
            {"action": "update", "items": [{"name": "toor dal", "price": 2}]})
    say(owner, "sugar 1kg 50")
    say(owner, "yes")
    summary = pick_all(owner, say(owner, "add toor dal 2 too"))
    assert "TOOR" in summary and "SUGAR" in summary, summary
