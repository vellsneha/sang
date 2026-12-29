from test_app import do_import
from test_bot import say

from app.bot.parse import occasion, price_list, top_count


def test_reading_counts_occasions_and_price_lists():
    assert top_count("Make a poster in new years theme with top 10 items from the list") == 10
    assert top_count("sugar 1kg 50") == 0
    assert occasion("sugar 1kg 50 new years theme")[::2] == ("Happy New Year", "sugar 1kg 50")
    assert price_list("1. 46\n2. 50") == [46, 50]
    assert price_list("rs 46, ₹50") == [46, 50]
    assert price_list("sugar 1kg 50") is None


def test_one_poster_holds_the_top_sellers(owner):
    do_import(owner)
    listed = say(owner, "Make a poster in new years theme with top 3 items")[0]["text"]
    count = sum(line[:2] in ("1.", "2.", "3.") for line in listed.splitlines())
    assert count and owner.get("/api/offers").json() == []
    assert f"I need {count} prices" in say(owner, "1 " * (count + 1))[0]["text"]
    summary = say(owner, "1 " * count)[0]["text"]
    assert "Happy New Year" in summary and "Reply YES" in summary
    replies = say(owner, "yes")
    assert [r["type"] for r in replies] == ["text", "image"]
    assert len(owner.get("/api/offers").json()) == count
    assert [r["type"] for r in say(owner, "another header")] == ["text", "image"]
