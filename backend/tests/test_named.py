from test_app import do_import
from test_bot import say

from app.bot import ai


def test_a_kilo_is_a_size_not_a_price():
    assert list(ai.mask("sugar 1 kilo ₹50")[1].values()) == [50]


def test_two_named_items_make_one_poster(owner):
    do_import(owner)
    replies = say(owner, "sugar 1kg 50 and toor dal 1kg 1")
    while "Reply with the number" in replies[0]["text"]:
        replies = say(owner, "1")
    assert "Reply YES" in replies[0]["text"], replies
    assert [r["type"] for r in say(owner, "yes")] == ["text", "image"]
    assert len(owner.get("/api/offers").json()) == 2


def test_items_said_one_after_another_are_both_read(owner):
    do_import(owner)
    replies = say(owner, "Sugar 1 kg ₹50 toor dal 1 kg ₹1")
    while "Reply with the number" in replies[0]["text"]:
        replies = say(owner, "1")
    assert "SUGAR" in replies[0]["text"] and "TOOR" in replies[0]["text"].upper(), replies


def test_only_the_missing_price_is_asked(owner):
    do_import(owner)
    replies = say(owner, "sugar 1kg 50 and toor dal 1kg")
    while "Reply with the number" in replies[0]["text"]:
        replies = say(owner, "1")
    assert "What is your selling price" in replies[0]["text"]
    assert "Reply YES" in say(owner, "1")[0]["text"]


def test_an_unknown_name_is_reported_and_nothing_is_dropped(owner, monkeypatch):
    do_import(owner)
    wish = ai.Wish("sugar", "", None, "", "", "", items=(("sugar", "1kg", 50), ("unicorn", "", 5)))
    monkeypatch.setattr(ai, "understand", lambda message, who: wish)
    assert "could not find: unicorn" in say(owner, "sugar 50 and unicorn 5")[0]["text"]


def test_an_unfound_item_never_reprices_the_one_waiting(owner):
    do_import(owner)
    say(owner, "sugar 1kg 50")
    assert "could not find" in say(owner, "unicorn 1kg 40")[0]["text"]
