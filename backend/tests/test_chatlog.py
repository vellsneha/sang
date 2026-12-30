from test_app import do_import
from test_telegram import chat, message  # noqa: F401  (chat is a fixture)

from app.bot import chatlog, telegram
from app.core import config


def _written():
    return "".join(p.read_text() for p in (config.VAR_DIR / "chatlog").glob("*.jsonl"))


def test_chats_are_recorded_only_when_switched_on(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setattr(chatlog, "VAR_DIR", config.VAR_DIR)
    monkeypatch.delenv("CHAT_LOG", raising=False)
    message("sugar 1kg 50")
    assert not (config.VAR_DIR / "chatlog").exists()
    monkeypatch.setenv("CHAT_LOG", "true")
    message("/start")
    assert any(data.get("text") == chatlog.NOTICE for _, data in chat)
    message("sugar 1kg 47")
    written = _written()
    assert "sugar 1kg 47" in written and '"from": "bot"' in written and "https://" not in written


def test_the_voice_note_itself_is_kept(owner, chat, monkeypatch):  # noqa: F811
    monkeypatch.setattr(chatlog, "VAR_DIR", config.VAR_DIR)
    monkeypatch.setenv("CHAT_LOG", "true")
    monkeypatch.setattr(telegram, "_download", lambda file_id: b"sound")
    telegram.handle_update({"message": {"chat": {"id": 111, "type": "private"}, "from": {"id": 111},
                                        "voice": {"file_id": "v", "duration": 3}}})
    kept = list((config.VAR_DIR / "chatlog" / "audio").glob("*_poster_111.ogg"))
    assert [p.read_bytes() for p in kept] == [b"sound"] and kept[0].name in _written()
