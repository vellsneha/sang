from app.core import translate as t
from app.marketing import copy
from app.shop import ai, voice
from app.shop import service


def test_prices_names_and_numbers_never_reach_the_translator(monkeypatch):
    sent = []
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    monkeypatch.setattr(t, "_ask", lambda text, language: sent.append(text) or f"அ {text}")
    out = t.translate("Thank you, Ravi. SUGAR 1 kg is ₹50.\nTotal: ₹1,050", "ta", ("Ravi",))
    assert "Ravi" in out and "SUGAR 1 kg" in out and "₹1,050" in out
    assert not any(word in " ".join(sent) for word in ("Ravi", "SUGAR", "50", "₹"))
    monkeypatch.setattr(t, "_ask", lambda text, language: "lost the placeholders")
    assert t.translate("Total: ₹50", "ta") == "Total: ₹50"  # English rather than a wrong figure


def test_the_shop_replies_in_the_customers_language(owner, monkeypatch):
    monkeypatch.setattr(service, "translate", lambda text, language, keep=(): f"{language}:{text}")
    service._chats.clear()

    def say(message):
        return owner.post("/api/shop/test-message", json={"text": message}).json()["replies"][0]

    assert say("tamil")["text"].startswith("ta:Welcome")
    reply = say("cart")
    assert reply["text"].startswith("ta:") and reply["buttons"][0]["id"] == "browse"
    assert say("english")["text"].startswith("en:")


def test_a_voice_note_is_answered_in_text_and_voice_without_prices_or_name(owner, monkeypatch):
    heard = ai.Heard("enakku sugar venum")
    heard.language = "ta"
    said = []
    monkeypatch.setattr(ai, "voice_available", lambda: True)
    monkeypatch.setattr(ai, "transcribe", lambda *a: heard)
    monkeypatch.setattr(service, "translate", lambda text, language, keep=(): f"{language}:{text}")
    monkeypatch.setattr(voice, "speak", lambda text, language: said.append((text, language)) or b"ID3")
    service._chats.clear()
    reply = owner.post("/api/shop/test-voice", files={"file": ("n.webm", b"x", "audio/webm")}).json()["replies"]
    assert reply[1]["text"].startswith("ta:") and reply[-1]["type"] == "audio" and said[0][1] == "ta"
    assert owner.get(f"/api/bot/files/{reply[-1]['file']}").content == b"ID3"
    words = voice.script([{"text": "SUGAR 1 kg\n₹50\nHow many?"},
                          {"text": "Thank you, Ravi.\n1. SUGAR 1 kg × 2: ₹1,100\nTotal: ₹1,100"}], "Ravi")
    assert "₹" not in words and "50" not in words and "Ravi" not in words and voice.NOTE in words


def test_posters_stay_in_three_languages():
    assert set(copy.TEXT) == {"en", "te", "hi"}


def test_typing_the_word_for_language_opens_the_list(owner):
    service._chats.clear()
    for word in ("भाषा", "language", "భాష"):
        reply = owner.post("/api/shop/test-message", json={"text": word}).json()["replies"][0]
        assert reply["type"] == "list" and reply["rows"][0]["id"] == "lang:en"
