import io
import json

from PIL import Image
from test_app import do_import
from test_bot import say

from app.bot import reader, service
from app.marketing.providers import background as images
from app.shop import ai as shop_ai
from app.shop import match


def fake_ai(monkeypatch, *answers):
    """Gemini answers these in turn; returns what it was sent."""
    sent, queue = [], list(answers)

    def ask(url, body, header, key):
        sent.append(json.loads(body["contents"][0]["parts"][0]["text"]))
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(queue.pop(0))}]}}]}

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(shop_ai, "_ask", ask)
    monkeypatch.setattr(match, "available", lambda: False)
    return sent


def items(*names):
    return [{"name": name, "size": size} for name, size in names]


def pick_all(owner, replies):
    while "Reply with the number" in replies[-1]["text"]:
        replies = say(owner, "1")
    return replies[-1]["text"]


def poster(*entries, **more):
    """The AI's answer: everything the poster should hold."""
    return {"intent": "poster", "items": list(entries), **more}


def sugar(**more):
    return {"name": "sugar", "size": "1kg", **more}


def dal(**more):
    return {"name": "toor dal", "size": "1kg", **more}


def test_a_discount_is_worked_out_from_the_mrp(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, poster(sugar(percent_off=10), dal(percent_off=10)))
    summary = pick_all(owner, say(owner, "sugar and toor dal everything on 10% off"))
    chat = next(iter(service._chats.values()))
    assert chat["prices"] == [int(mrp * 9 / 10) for mrp in chat["mrps"]], summary
    assert "Reply YES" in summary and "% off" in summary
    assert [r["type"] for r in say(owner, "yes")] == ["text", "image"]


def test_the_ai_sees_the_items_in_hand_but_never_an_mrp(owner, monkeypatch):
    do_import(owner)
    sent = fake_ai(monkeypatch, poster(sugar(price=1), dal(price=1)),
                   poster({"n": 1, "percent_off": 10}, {"n": 2, "percent_off": 10}))
    pick_all(owner, say(owner, "sugar and toor dal 1 each"))
    reply = say(owner, "10% off from the mrp not 1 res")[-1]["text"]
    assert "SUGAR" in reply and "TOOR" in reply and "% off" in reply, reply
    context = sent[1]
    assert context["earlier"] == ["sugar and toor dal 1 each"] and len(context["poster"]) == 2
    assert "Reply YES" in context["question"]
    everything = json.dumps(context)
    assert "MRP" not in everything and "₹" not in everything and 'mrp":' not in everything
    assert owner.get("/api/offers").json() == []


def test_only_one_of_a_finished_poster(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, poster(sugar(price=2), dal(price=2)), poster({"n": 2}))
    pick_all(owner, say(owner, "sugar toor dal 2 each"))
    say(owner, "yes")
    summary = pick_all(owner, say(owner, "poster for just one product, the dal"))
    assert "TOOR" in summary and "SUGAR" not in summary and "₹2" in summary, summary


def test_another_product_makes_a_new_poster(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, poster(sugar(price=50)), poster(dal(price=2)))
    say(owner, "sugar 1kg 50")
    say(owner, "yes")
    summary = pick_all(owner, say(owner, "now toor dal 2"))
    assert "TOOR" in summary and "SUGAR" not in summary, summary


def test_a_later_price_survives_the_earlier_discount_being_repeated(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, poster(sugar(percent_off=10), dal(percent_off=10)),
            poster({"n": 1, "price": 2}, {"n": 2}),
            poster({"n": 1, "percent_off": 10}, {"n": 2, "percent_off": 10}))
    pick_all(owner, say(owner, "sugar toor dal 10% off"))
    say(owner, "sugar at 2")
    say(owner, "sorry, 2 is right")
    assert next(iter(service._chats.values()))["prices"][0] == 2


def test_a_word_of_approval_is_not_a_yes(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, poster(sugar(percent_off=10)), {"intent": "approve"})
    pick_all(owner, say(owner, "sugar 10% off"))
    assert "Reply YES" in say(owner, "looks great go ahead")[0]["text"]
    assert owner.get("/api/offers").json() == []


def test_an_unclear_message_gets_a_question(owner, monkeypatch):
    do_import(owner)
    fake_ai(monkeypatch, {"intent": "ask", "ask": "Which oil do you mean?"})
    assert say(owner, "that one")[0]["text"] == "Which oil do you mean?"


def test_phone_numbers_go_but_prices_stay():
    said = reader.clean("46 50 120 900 and call 98765 43210, sugar ₹50")
    assert "46 50 120 900" in said and "₹50" in said and "43210" not in said


def test_a_new_background_keeps_the_item(owner, monkeypatch):
    do_import(owner)
    picture = io.BytesIO()
    Image.new("RGB", (90, 160), "green").save(picture, "PNG")
    made = []
    monkeypatch.setattr(images, "generate", lambda body: made.append(1) or (picture.getvalue(), "png"))
    fake_ai(monkeypatch,
            {"intent": "poster", "items": [{"name": "sugar", "size": "1kg", "price": 50}]},
            {"intent": "look", "design": "change the background"})
    say(owner, "sugar 1kg 50")
    say(owner, "yes")
    replies = say(owner, "change the background")
    assert [r["type"] for r in replies][:2] == ["text", "image"] and made == [1], replies
