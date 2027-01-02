import json

from test_app import do_import

from app.bot import kapso


def test_only_new_messages_from_the_owner_reach_the_shop(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("WHATSAPP_OWNER_NUMBER", "91 90000 00000")
    monkeypatch.delenv("KAPSO_TEST_NUMBER", raising=False)
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    sent = []
    monkeypatch.setattr(kapso, "_call", lambda method, url, body=None, content_type="": sent.append(json.loads(body)))
    kapso._seen.clear()

    def message(sender, number, at=200):
        return {"id": number, "from": sender, "timestamp": str(at), "type": "text", "text": {"body": "sugar"}}

    kapso.handle_new("1", [message("918888888888", "a"), message("919000000000", "b", at=50)], since=100)
    assert sent == []
    kapso.handle_new("1", [message("919000000000", "c")], since=100)
    count = len(sent)
    assert sent[0]["status"] == "read" and sent[0]["message_id"] == "c"  # then the reply
    assert count > 1 and sent[1]["to"] == "919000000000" and sent[1]["type"] in ("text", "interactive")
    kapso.handle_new("1", [message("919000000000", "c")], since=100)  # seen already
    assert len(sent) == count


def test_posters_after_switching_and_back(owner, monkeypatch):
    do_import(owner)
    monkeypatch.delenv("KAPSO_TEST_NUMBER", raising=False)
    monkeypatch.setenv("WHATSAPP_OWNER_NUMBER", "919000000000")
    monkeypatch.setenv("WHATSAPP_OWNER_EMAIL", "owner@t.local")
    sent = []

    def call(method, url, body=None, content_type="application/json"):
        if url.endswith("/media"):
            return {"id": "media-1"}
        sent.append(json.loads(body))
        return {"messages": [{"id": f"wamid.{len(sent)}"}]}

    monkeypatch.setattr(kapso, "_call", call)
    kapso._seen.clear()
    kapso._posting.clear()

    def say(number, text, replied_to=""):
        message = {"id": number, "from": "919000000000", "timestamp": "200", "type": "text", "text": {"body": text}}
        if replied_to:
            message["context"] = {"id": replied_to}
        kapso.handle_new("1", [message], since=100)

    say("1", "poster")
    say("2", "sugar 1kg 50")
    assert sent[-1]["interactive"]["action"]["buttons"][0]["reply"]["id"] == "yes"
    say("3", "yes")
    assert [m["type"] for m in sent[-2:]] == ["image", "sticker"]
    picture = f"wamid.{len(sent) - 1}"
    say("4", "another header", replied_to=picture)
    assert [m["type"] for m in sent[-2:]] == ["image", "sticker"]
    say("5", "shop")
    # The welcome menu is full, so the feedback button follows it.
    assert "Welcome" in sent[-2]["interactive"]["body"]["text"]
    assert sent[-1]["interactive"]["action"]["buttons"][0]["reply"]["id"] == "feedback"


def test_browse_items_opens_the_shop_in_one_tap():
    menu = {"type": "buttons", "text": "Welcome!", "buttons": [{"id": "browse", "title": "Browse items"},
            {"id": "cart", "title": "My cart"}, {"id": "langs:0", "title": "Language"}]}
    link, others = kapso.one_tap([menu], "https://shop.example/s/x")
    assert link["type"] == "link" and link["button"] == "🛒 Browse items" and link["text"] == "Welcome!"
    assert [b["id"] for b in others["buttons"]] == ["cart", "langs:0"]
    assert [b["id"] for b in kapso.with_feedback([link, others])[-1]["buttons"]] == ["cart", "langs:0", "feedback"]
    assert kapso.one_tap([menu], "") == [menu]  # with no page, the chat's own list still works
