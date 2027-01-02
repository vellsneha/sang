"""Sang on WhatsApp through Kapso's sandbox, for trying it out: the shop chat,
and the poster maker after sending "poster" ("shop" switches back).

    python -m app.bot.kapso

It asks Kapso for new messages, so nothing on this machine is exposed to the
internet. Only the owner's number is answered; orders are marked as test."""

import json
import logging
import os
import re
import ssl
import time
import urllib.request
import uuid
from collections import OrderedDict
from pathlib import Path

import certifi
from sqlalchemy import select

from app.bot import service
from app.core.config import VAR_DIR
from app.db.core import Session
from app.db.models_core import User
from app.shop import ai as shop_ai
from app.shop import manage, web
from app.shop import service as shop

log = logging.getLogger("uvicorn.error")
API = "https://api.kapso.ai"
EVERY = 3  # seconds between looks
_seen: OrderedDict[str, None] = OrderedDict()
_posting: set[str] = set()  # who switched to the poster maker
WELCOME = ("Poster maker. Send an item and price, such as: sugar 1kg 50\n"
           "Swipe on a poster to reply and change it. Send shop to go back to shopping.")
MEDIA = {"image": "image/png", "sticker": "image/webp", "audio": "audio/mpeg"}


def _setting(name: str) -> str:
    return os.environ.get(name, "").strip()


def _call(method: str, url: str, body: bytes | None = None, content_type: str = "application/json") -> dict:
    request = urllib.request.Request(url, body, {"x-api-key": _setting("KAPSO_API_KEY"), "content-type": content_type},
                                     method=method)
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=60, context=context) as response:
        return json.loads(response.read() or b"{}")


def _messages_url(number_id: str, path: str) -> str:
    return f"{API}/meta/whatsapp/v24.0/{number_id}/{path}"


def _upload(number_id: str, path: Path, mime: str) -> str:
    boundary = uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="messaging_product"\r\n\r\nwhatsapp\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n")
    body = head.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return _call("POST", _messages_url(number_id, "media"), body, f"multipart/form-data; boundary={boundary}")["id"]


def buttoned(reply: dict) -> list[dict]:
    """A poster maker's reply, with Yes and No to tap where a yes is asked for."""
    if reply["type"] != "text":
        return [reply]
    buttons = reply.get("buttons")
    if not buttons and "Reply YES" in reply["text"]:
        buttons = [{"id": "yes", "title": "Yes"}, {"id": "no", "title": "No"}]
    if not buttons:
        return [reply]
    if len(reply["text"]) <= 1024:  # the most a message with buttons can hold
        return [{"type": "buttons", "text": reply["text"], "buttons": buttons}]
    return [{"type": "text", "text": reply["text"]}, {"type": "buttons", "text": "Confirm?", "buttons": buttons}]


def one_tap(replies: list[dict], url: str) -> list[dict]:
    """A reply button cannot open a page, so a message offering Browse items opens the shop itself.
    Its other buttons follow under a pointing hand, which needs no translating."""
    out = []
    for reply in replies:
        buttons = reply.get("buttons", [])
        browse = next((b for b in buttons if b["id"] == "browse"), None)
        if not (url and browse) or len(reply["text"]) > 1024:
            out.append(reply)
            continue
        out.append({"type": "link", "text": reply["text"], "button": f"🛒 {browse['title']}"[:20], "url": url})
        if others := [b for b in buttons if b is not browse]:
            out.append({"type": "buttons", "text": "👇", "buttons": others})
    return out


def with_feedback(replies: list[dict]) -> list[dict]:
    """WhatsApp has no floating button, so the shop's messages carry one where there is room."""
    button = {"id": "feedback", "title": "💬 Feedback"}
    last = next((i for i in range(len(replies) - 1, -1, -1) if replies[i]["type"] != "audio"), None)
    if last is None:
        return replies
    reply, out = replies[last], list(replies)
    had = reply.get("buttons", [])
    if reply["type"] in ("text", "buttons") and len(had) < 3 and len(reply["text"]) <= 1024:
        out[last] = {**reply, "type": "buttons", "buttons": [*had, button]}
    elif reply["type"] == "link" or any(b["id"] == "browse" for b in had) and len(had) == 3:
        # The welcome menu and the shop link are full, so the button follows them.
        out.insert(last + 1, {"type": "buttons", "text": "Complaint or suggestion?", "buttons": [button]})
    return out


def message_for(reply: dict) -> tuple[str, dict]:
    """A shop reply in WhatsApp's shape."""
    if reply["type"] == "buttons":
        buttons = [{"type": "reply", "reply": {"id": b["id"], "title": b["title"]}} for b in reply["buttons"][:3]]
        return "interactive", {"type": "button", "body": {"text": reply["text"][:1024]}, "action": {"buttons": buttons}}
    if reply["type"] == "link":
        return "interactive", {"type": "cta_url", "body": {"text": reply["text"]},
                               "action": {"name": "cta_url", "parameters": {
                                   "display_text": reply.get("button", "Open shop"), "url": reply["url"]}}}
    if reply["type"] == "list":
        rows = [{"id": r["id"], "title": r["title"], "description": r["description"]} for r in reply["rows"][:10]]
        return "interactive", {"type": "list", "body": {"text": reply["text"][:1024]},
                               "action": {"button": "Choose", "sections": [{"rows": rows}]}}
    return "text", {"body": reply["text"][:4096]}


def _send(number_id: str, to: str, reply: dict) -> None:
    if (kind := reply["type"]) in MEDIA:
        content = {"id": _upload(number_id, VAR_DIR / "bot" / reply["file"], MEDIA[kind])}
    else:
        kind, content = message_for(reply)
    body = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to, "type": kind, kind: content}
    sent = _call("POST", _messages_url(number_id, "messages"), json.dumps(body).encode())
    if kind in ("image", "sticker") and sent and sent.get("messages"):
        service.remember_sent(sent["messages"][0]["id"], reply["file"])  # so a reply to it edits it


def _voice(message: dict) -> bytes:
    url = message.get("kapso", {}).get("media_url", "")
    if not url.startswith("https://"):
        return b""
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(url, timeout=60, context=context) as response:
        return response.read(2_000_001)


def _replies(db, user: User, sender: str, message: dict) -> list[dict]:
    tapped = message.get("interactive", {})
    said = (tapped.get("button_reply") or tapped.get("list_reply") or {}).get("id") \
        or message.get("text", {}).get("body", "")
    command = said.strip().lstrip("/").lower()
    if command in ("poster", "shop"):
        _posting.add(sender) if command == "poster" else _posting.discard(sender)
        if command == "poster":
            return [service.text(WELCOME), manage.reply(user.store_id, f"wa-{sender}")]
        said = "hi"
    audio = _voice(message) if message.get("type") == "audio" else b""
    if not (said or audio):
        return []
    if sender not in _posting:
        customer = f"test-wa-{sender}"
        if not audio and command in ("browse", "browse items") and (url := web.link(user.store_id, customer)):
            return with_feedback([{"type": "link", "text": "Pick your items and send them as one order.", "url": url}])
        replies = (shop.handle_voice(db, user.store_id, customer, audio, "audio/ogg") if audio
                   else shop.handle(db, user.store_id, customer, said[:1000]))
        link = web.link(user.store_id, customer) if any(
            b["id"] == "browse" for r in replies for b in r.get("buttons", [])) else ""
        return with_feedback(one_tap(replies, link))
    if command in manage.COMMANDS:  # only the owner's number gets this far
        return [manage.reply(user.store_id, f"wa-{sender}")]
    who = {"user_id": user.id, "store_id": user.store_id, "role": "owner", "person": f"wa-{sender}"}
    reply_to = service.sent_file(message.get("context", {}).get("id", "") if message.get("context") else "")
    if audio:
        heard = shop_ai.transcribe(audio, "audio/ogg", f"owner-wa-{sender}", "transcribe")
        if not heard:
            return [service.text("I could not hear that. Please try again, or type it.")]
        replies = service.spoken(db, who, heard, reply_to)
    else:
        replies = service.handle(db, who, said[:300], reply_to)
    return [shaped for reply in replies for shaped in buttoned(reply)]


def _typing(number_id: str, message_id: str) -> None:
    """Two blue ticks and "typing…", so a slow answer does not look like silence."""
    body = {"messaging_product": "whatsapp", "status": "read", "message_id": message_id,
            "typing_indicator": {"type": "text"}}
    try:
        _call("POST", _messages_url(number_id, "messages"), json.dumps(body).encode())
    except Exception as error:  # only a courtesy
        log.info("Kapso: no typing sign: %s", type(error).__name__)


def answer(number_id: str, sender: str, message: dict) -> None:
    with Session() as db:
        user = db.scalar(select(User).where(
            User.email == (_setting("WHATSAPP_OWNER_EMAIL") or "owner@store.local"),
            User.role == "owner", User.is_active))
        if not user:
            log.error("Kapso: no active owner account")
            return
        replies = _replies(db, user, sender, message)
    for reply in replies:
        try:  # the sandbox may refuse some kinds, such as audio; the rest still go
            _send(number_id, sender, reply)
        except Exception as error:
            log.warning("Kapso refused a %s reply: %s %s", reply["type"], type(error).__name__,
                        getattr(error, "code", ""))


def fetch(number_id: str) -> list[dict]:
    """The latest messages received, oldest first."""
    query = "direction=inbound&limit=20&fields=kapso(direction,media_url)"
    return _call("GET", _messages_url(number_id, f"messages?{query}")).get("data", [])[::-1]


def handle_new(number_id: str, messages: list[dict], since: float) -> None:
    owner = re.sub(r"\D", "", _setting("KAPSO_TEST_NUMBER") or _setting("WHATSAPP_OWNER_NUMBER"))
    for message in messages:
        if message.get("id") in _seen or float(message.get("timestamp") or 0) < since:
            continue
        _seen[message.get("id")] = None
        while len(_seen) > 500:
            _seen.popitem(last=False)
        sender = re.sub(r"\D", "", message.get("from") or "")
        log.info("Kapso: a %s message", message.get("type"))  # never the number or the words
        if not owner or sender != owner:
            log.info("Kapso: ignored a message from another number")
            continue
        try:
            _typing(number_id, message.get("id"))
            answer(number_id, sender, message)
        except Exception as error:
            log.error("Kapso message failed: %s %s", type(error).__name__, getattr(error, "code", ""))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    since, number_id = time.time() - 60, ""  # older messages were for an earlier run
    while True:
        try:
            if not number_id:
                numbers = _call("GET", f"{API}/platform/v1/whatsapp/phone_numbers")["data"]
                number_id = next(n["phone_number_id"] for n in numbers if n.get("kind") == "sandbox")
                log.info("Kapso WhatsApp sandbox: listening")
            handle_new(number_id, fetch(number_id), since)
        except Exception as error:
            log.warning("Kapso unreachable: %s %s", type(error).__name__, getattr(error, "code", ""))
            time.sleep(15)
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
