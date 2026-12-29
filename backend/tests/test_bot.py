import io
import os
import time
from decimal import Decimal

from PIL import Image
from test_app import do_import

from app.bot import ai, service
from app.bot.parse import parse
from app.core import config
from app.core.config import VAR_DIR
from app.db.marketing import Session as MarketingSession
from app.marketing import cleanup
from app.marketing.providers import background as images


def say(client, message):
    response = client.post("/api/bot/message", json={"text": message})
    assert response.status_code == 200, response.text
    return response.json()["replies"]


def test_message_parts_are_read():
    r = parse("Sugar 1 KG 50, Sankranti")
    assert (r.words, r.size, r.price, r.style) == (["sugar"], "1kg", Decimal(50), "sankranti")
    r = parse("aashirvaad atta 10kg at rs 500 diwali telugu")
    assert (r.words, r.size, r.price, r.style, r.language) == (
        ["aashirvaad", "atta"], "10kg", Decimal(500), "diwali", "te")
    assert parse("toor dal").price is None


def test_nothing_is_approved_until_yes(owner):
    do_import(owner)
    assert "Reply YES" in say(owner, "sugar 1kg 50, sankranti")[0]["text"]
    assert owner.get("/api/offers").json() == []
    say(owner, "no")
    say(owner, "yes")
    assert owner.get("/api/offers").json() == []


def test_yes_approves_and_returns_an_image_and_a_small_sticker(owner):
    do_import(owner)
    say(owner, "sugar 1kg 50")
    assert "not above the MRP" in say(owner, "99")[0]["text"]
    say(owner, "55")
    replies = say(owner, "YES")
    assert [r["type"] for r in replies] == ["text", "image", "sticker"]
    assert [o["selling_price"] for o in owner.get("/api/offers").json()] == ["55.00"]
    path = config.VAR_DIR / "bot" / replies[2]["file"]
    assert path.stat().st_size <= 100_000 and Image.open(path).size == (512, 512)
    assert owner.get(f"/api/bot/files/{replies[1]['file']}").status_code == 200


def test_only_the_owner_of_that_store_can_use_it(owner, staff, other):
    do_import(owner)
    assert staff.post("/api/bot/message", json={"text": "sugar 50"}).status_code == 403
    assert "could not find" in say(other, "sugar 50")[0]["text"]
    say(owner, "sugar 1kg 50")
    name = say(owner, "yes")[1]["file"]
    assert other.get(f"/api/bot/files/{name}").status_code == 404


def test_no_price_reaches_either_ai():
    masked, prices = ai.mask("sugar 1kg 50 rupees, rajni 2 kg ₹110.50")
    assert masked == "sugar 1kg PRICEA rupees, rajni 2 kg ₹PRICEB"
    assert list(prices.values()) == [Decimal(50), Decimal("110.50")]
    assert ai.clean_design("red ₹50 ribbons, 25% snow!") == "red ribbons, snow"
    body = images.payload(images.BackgroundRequest(style="clean", format="status"), "snow and ribbons")
    assert "snow and ribbons themed" in body["contents"][0]["parts"][0]["text"]


def test_described_look_makes_one_new_frame_after_yes(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setattr(ai, "understand", lambda m, c: ai.Wish("sugar", "1kg", Decimal(55), "", "", "snow"))
    made = []
    picture = io.BytesIO()
    Image.new("RGB", (90, 160), "green").save(picture, "PNG")
    monkeypatch.setattr(images, "generate", lambda body: made.append(body) or (picture.getvalue(), "png"))
    assert "New design: snow" in say(owner, "sugar 1kg 55 with a snowy christmas look please")[0]["text"]
    assert made == []  # nothing is spent before YES
    assert [r["type"] for r in say(owner, "yes")] == ["text", "image", "sticker"]
    assert len(made) == 1 and "55" not in str(made[0]["contents"])
    assert len(owner.get("/api/backgrounds?style=clean").json()) == 1


def test_hidden_prices_survive_the_privacy_filter():
    assert "PRICEA" in ai.shop_ai.scrub(ai.mask("sugar 50 rupees")[0])


def test_the_last_poster_can_be_edited_without_new_approval(owner):
    do_import(owner)
    service._last.clear()
    say(owner, "sugar 1kg 55")
    say(owner, "yes")
    replies = say(owner, "i want a better header design")  # no AI needed for this one
    assert "header" in replies[0]["text"] and [r["type"] for r in replies] == ["text", "image", "sticker"]
    assert len(owner.get("/api/offers").json()) == 1
    assert "I can change" in say(owner, "please make everything nicer somehow")[0]["text"]


def test_heading_words_and_background_edits(owner, monkeypatch):
    do_import(owner)
    say(owner, "sugar 1kg 55")
    say(owner, "yes")
    wish = {"changes": ["headline", "background"], "headline": "Christmas Sale", "theme": "", "language": "",
            "design": "stars", "price": None}
    monkeypatch.setattr(ai, "edit", lambda m, c: wish)
    made = []
    picture = io.BytesIO()
    Image.new("RGB", (90, 160), "green").save(picture, "PNG")
    monkeypatch.setattr(images, "generate", lambda body: made.append(body) or (picture.getvalue(), "png"))
    replies = say(owner, "call it christmas sale with stars behind")
    assert "Christmas Sale" in replies[0]["text"] and "new background" in replies[0]["text"]
    assert [r["type"] for r in replies] == ["text", "image", "sticker"]  # drawn once, without asking
    assert len(made) == 1
    wish.update(changes=["background"], headline="", design="")  # no look described
    assert [r["type"] for r in say(owner, "new background please")] == ["text", "image", "sticker"]
    assert len(made) == 2


def test_changes_go_to_the_poster_being_made_not_the_previous_one(owner):
    do_import(owner)
    service._last.clear()
    say(owner, "sugar 1kg 55")
    say(owner, "yes")
    previous = dict(service._last[1])
    say(owner, "toor dal 140")
    assert "I can change" in say(owner, "hmm not sure")[0]["text"]
    assert "header" in say(owner, "another header")[0]["text"]
    assert service._last[1] == previous  # the finished sugar poster is untouched
    assert say(owner, "yes")[1]["type"] == "image"  # toor dal is still waiting and gets approved
    assert service._last[1]["header"] == "band"
    assert {o["product_name"] for o in owner.get("/api/offers").json()} == {"SUGAR", "TOOR DAL"}


def test_an_old_poster_can_be_edited_even_after_a_restart_or_a_new_price(owner):
    do_import(owner)
    say(owner, "sugar 1kg 55")
    old = say(owner, "yes")[1]["file"]
    say(owner, "toor dal 140")
    say(owner, "yes")
    service._last.clear()  # as after a restart
    service._chats.clear()

    def reply(message):
        return owner.post("/api/bot/message", json={"text": message, "reply_to": old}).json()["replies"]

    assert [r["type"] for r in reply("another header")] == ["text", "image", "sticker"]
    assert "Reply YES" in reply("52")[0]["text"]  # a new price still needs approval
    say(owner, "yes")
    assert "now ₹52" in reply("another header")[0]["text"]  # never redrawn with the replaced price
    assert "do not have" in owner.post("/api/bot/message", json={
        "text": "x", "reply_to": "../../.env"}).json()["replies"][0]["text"]


def test_only_three_versions_and_thirty_days_of_posters_are_kept(owner):
    do_import(owner)
    service._last.clear()
    say(owner, "sugar 1kg 55")
    files = [say(owner, "yes")[1]["file"]]
    files += [say(owner, "another header")[1]["file"] for _ in range(3)]
    folder = VAR_DIR / "bot"
    assert [(folder / f).exists() for f in files] == [False, True, True, True]

    say(owner, "toor dal 140")
    other = say(owner, "yes")[1]["file"]
    old = time.time() - 31 * 86400
    for path in folder.glob(files[-1].split(".")[0] + ".*"):
        os.utime(path, (old, old))
    (VAR_DIR / "backgrounds").mkdir(parents=True, exist_ok=True)
    frame = VAR_DIR / "backgrounds" / "keep.png"
    frame.write_bytes(b"x")
    os.utime(frame, (old, old))
    with MarketingSession() as db:
        cleanup.old_posters(db)
    assert not (folder / files[-1]).exists() and (folder / other).exists() and frame.exists()
