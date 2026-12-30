import pytest
from test_app import do_import

from app.bot import telegram
from app.shop import feedback

OWNER = 111


@pytest.fixture
def chat(monkeypatch):
    monkeypatch.setenv("TELEGRAM_OWNER_ID", str(OWNER))
    monkeypatch.setenv("TELEGRAM_OWNER_EMAIL", "owner@t.local")
    monkeypatch.delenv("TELEGRAM_OPEN_SHOP", raising=False)
    sent = []

    def call(method, data, file=None, bot=""):
        sent.append((method, data))
        return {"message_id": len(sent)}

    monkeypatch.setattr(telegram, "_call", call)
    monkeypatch.setattr(telegram, "_bot", "poster")
    return sent


def message(text, person=OWNER, replied_to=None):
    body = {"chat": {"id": person, "type": "private"}, "from": {"id": person}, "text": text}
    if replied_to:
        body["reply_to_message"] = {"message_id": replied_to}
    telegram.handle_update({"message": body})


def test_the_owner_makes_a_poster_and_edits_it_by_replying(owner, chat):
    do_import(owner)
    message("sugar 1kg 50")
    assert chat[0][1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == "yes"
    telegram.handle_update({"callback_query": {"id": "q", "data": "yes", "from": {"id": OWNER},
                                               "message": {"chat": {"id": OWNER, "type": "private"}}}})
    methods = [m for m, _ in chat]
    assert methods[-2:] == ["sendPhoto", "sendSticker"]
    photo = methods.index("sendPhoto") + 1  # its message id
    del chat[:]
    message("another header", replied_to=photo)
    assert [m for m, _ in chat] == ["sendMessage", "sendPhoto", "sendSticker"]


def test_strangers_get_nothing_until_the_shop_is_opened(owner, chat, monkeypatch):
    do_import(owner)
    message("sugar 1kg 50", person=222)
    assert "not open" in chat[-1][1]["text"]
    assert owner.get("/api/offers").json() == []
    monkeypatch.setenv("TELEGRAM_OPEN_SHOP", "true")
    message("sugar 1kg 50", person=222)
    assert "not open" in chat[-1][1]["text"]  # opening the shop never opens the poster bot
    monkeypatch.setattr(telegram, "_bot", "shop")
    message("sugar", person=222)
    assert "How many" in chat[-1][1]["text"]


def test_a_listed_person_can_make_posters_without_touching_the_owners_chat(owner, chat, monkeypatch):
    do_import(owner)
    message("sugar 1kg 50", person=222)
    assert "Your Telegram ID is 222" in chat[-1][1]["text"]
    monkeypatch.setenv("TELEGRAM_POSTER_IDS", "555, 222")
    message("sugar 1kg 50")
    message("sugar 1kg 55", person=222)
    message("yes")
    assert [o["selling_price"] for o in owner.get("/api/offers").json()] == ["50.00"]


def test_a_voice_note_makes_a_poster_but_cannot_approve_it(owner, chat, monkeypatch):
    do_import(owner)
    words = iter(["Sugar 1 kilo ₹50.", "Yes."])
    monkeypatch.setattr(telegram.shop.ai, "voice_available", lambda: True)
    monkeypatch.setattr(telegram.shop.ai, "transcribe", lambda audio, mime, who, mode: next(words))
    monkeypatch.setattr(telegram, "_download", lambda file_id: b"sound")
    note = {"chat": {"id": OWNER, "type": "private"}, "from": {"id": OWNER},
            "voice": {"file_id": "v", "duration": 3}}
    telegram.handle_update({"message": note})
    assert "Reply YES" in chat[-1][1]["text"] and "50" in chat[-1][1]["text"]
    telegram.handle_update({"message": note})
    assert chat[-1][1]["text"] == "Please tap to confirm."
    assert owner.get("/api/offers").json() == []


def test_the_shop_bot_takes_orders_and_never_makes_posters(owner, chat, monkeypatch):
    do_import(owner)
    monkeypatch.setattr(telegram, "_bot", "shop")
    message("/start")
    assert "Welcome" in chat[-1][1]["text"]
    message("sugar")
    assert "How many" in chat[-1][1]["text"]
    message("yes")
    assert owner.get("/api/offers").json() == []


def test_before_an_owner_is_set_the_bot_only_gives_the_id(chat, monkeypatch):
    monkeypatch.setenv("TELEGRAM_OWNER_ID", "")
    message("sugar 1kg 50", person=333)
    assert "333" in chat[0][1]["text"]


def test_a_second_owner_has_the_same_access_and_alerts(owner, chat, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OWNER_ID", f"{OWNER}, 333")
    message("sugar 1kg 50", person=333)
    assert "Reply YES" in chat[-1][1]["text"]
    told = []
    monkeypatch.setattr(feedback, "tell", lambda to, text, store_id=0: told.append(to))
    feedback.tell_owner("New order")
    assert told == [OWNER, 333]
