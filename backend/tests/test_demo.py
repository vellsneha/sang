import io

from PIL import Image
from test_app import do_import
from test_telegram import chat, message  # noqa: F401  (chat is a fixture)

from app.bot import demo
from app.marketing.providers import background as images

VISITOR = 999


def _texts(sent):
    return " ".join(data.get("text", "") for _, data in sent)


def test_strangers_are_refused_until_the_poster_demo_is_opened(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.delenv("TELEGRAM_OPEN_POSTER", raising=False)
    message("sugar 1kg 50", person=VISITOR)
    assert "not open to you" in _texts(chat)


def test_a_visitor_works_in_a_store_of_their_own(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OPEN_POSTER", "true")
    real = owner.get("/api/products?search=sugar").json()
    message("/start", person=VISITOR)
    assert "only these 20 items" in _texts(chat) and "SUGAR" in _texts(chat)
    message("sugar 1kg 41", person=VISITOR)
    message("yes", person=VISITOR)
    assert [m for m, _ in chat][-2:] == ["sendPhoto", "sendSticker"]
    assert owner.get("/api/offers").json() == []  # the real store has no new offer
    assert owner.get("/api/products?search=sugar").json() == real  # nor a new price
    chat.clear()
    message("manage", person=VISITOR)
    assert "Only the store owner" in _texts(chat)
    message("unicorn soap 1kg 10", person=VISITOR)
    assert "This is a demo" in _texts(chat)


def test_a_visitor_can_only_make_a_few_backgrounds_a_day(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OPEN_POSTER", "true")
    picture = io.BytesIO()
    Image.new("RGB", (90, 160), "green").save(picture, "PNG")
    made = []
    monkeypatch.setattr(images, "generate", lambda body: made.append(1) or (picture.getvalue(), "png"))
    monkeypatch.setattr(demo, "PER_VISITOR", 1)
    for _ in range(2):
        message("sugar 1kg 41, christmas design with snow", person=VISITOR)
        message("yes", person=VISITOR)
    assert len(made) == 1  # the second one is refused
