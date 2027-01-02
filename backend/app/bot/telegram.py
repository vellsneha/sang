"""Sang on Telegram, as two bots:

    python -m app.bot.telegram poster   the owner's poster chat
    python -m app.bot.telegram shop     the customers' shop chat

They ask Telegram for new messages, so nothing on this machine is exposed to the
internet. The poster bot answers the owner and those in TELEGRAM_POSTER_IDS, and others only when
TELEGRAM_OPEN_POSTER=true. Each of those owns a demo store of their own, which is also the shop they order from.
The shop bot answers the owner (orders marked as test), and others only when TELEGRAM_OPEN_SHOP=true."""

import json
import logging
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import certifi
from sqlalchemy import select

from app.bot import chatlog, demo, service
from app.core.config import VAR_DIR, telegram_owners
from app.db.core import Session
from app.db.models_core import User
from app.shop import manage, web
from app.shop import service as shop

log = logging.getLogger("sang.telegram")
TOKENS = {"poster": "TELEGRAM_BOT_TOKEN", "shop": "TELEGRAM_SHOP_BOT_TOKEN"}
_bot = "poster"  # which of the two this process runs
WELCOME = ("Poster maker. Send an item and price, such as: sugar 1kg 50\n"
           "Reply to a poster to change it.")


def _token(bot: str = "") -> str:
    return os.environ[TOKENS[bot or _bot]]


def _call(method: str, data: dict, file: tuple[str, Path] | None = None, bot: str = ""):
    url = f"https://api.telegram.org/bot{_token(bot)}/{method}"
    if file:
        field, path = file
        boundary = uuid.uuid4().hex
        body = "".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
                       for k, v in data.items()).encode()
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{path.name}"\r\n'
                 "\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        headers = {"content-type": f"multipart/form-data; boundary={boundary}"}
    else:
        body, headers = json.dumps(data).encode(), {"content-type": "application/json"}
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=90, context=context) as response:
        return json.load(response)["result"]


def _download(file_id: str) -> bytes:
    path = _call("getFile", {"file_id": file_id})["file_path"]
    url = f"https://api.telegram.org/file/bot{_token()}/{path}"
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(url, timeout=60, context=context) as response:
        return response.read(2_000_001)


def _send(chat: int, reply: dict) -> None:
    kind = reply["type"]
    if kind in ("image", "sticker", "audio"):
        method, field = {"image": ("sendPhoto", "photo"), "sticker": ("sendSticker", "sticker"),
                         "audio": ("sendVoice", "voice")}[kind]
        sent = _call(method, {"chat_id": chat}, (field, VAR_DIR / "bot" / reply["file"]))
        if kind != "audio":  # so that replying to it edits that poster
            service.remember_sent(f"tg:{chat}:{sent['message_id']}", reply["file"])
        return
    message = {"chat_id": chat, "text": reply["text"]}
    if kind == "url":  # goes to another chat
        button = {"text": reply["button"], "url": reply["url"]}
        _call("sendMessage", {**message, "reply_markup": {"inline_keyboard": [[button]]}})
        return
    if kind == "link":  # opens as a panel inside Telegram
        button = {"text": reply.get("button", "Open shop"), "web_app": {"url": reply["url"]}}
        _call("sendMessage", {**message, "reply_markup": {"inline_keyboard": [[button]]}})
        return
    shop_page = web.menu_url() if _bot == "shop" else ""
    buttons = [[{"text": b["title"], "web_app": {"url": shop_page}} if b["id"] == "browse" and shop_page
                else {"text": b["title"], "callback_data": b["id"]}] for b in reply.get("buttons", [])]
    buttons += [[{"text": row["description"], "callback_data": row["id"]}] for row in reply.get("rows", [])]
    if "Reply YES" in reply["text"]:
        buttons = [[{"text": "Yes", "callback_data": "yes"}, {"text": "No", "callback_data": "no"}]]
    if buttons:
        message["reply_markup"] = {"inline_keyboard": buttons}
    _call("sendMessage", message)


def _poster_voice(db, who: dict, voice: dict, reply_to: str) -> list[dict]:
    """A voice note for the poster maker."""
    heard = None
    if voice.get("duration", 0) <= 30 and shop.ai.voice_available():
        # "transcribe" writes spoken numbers as digits, which the price reading needs.
        heard = shop.ai.transcribe(_download(voice["file_id"]), "audio/ogg", f"owner-{who['person']}", "transcribe")
    if not heard:
        return [service.text("I could not hear that. Send a voice note of up to 30 seconds, or type it.")]
    return service.spoken(db, who, heard, reply_to)


def answer(chat: int, person: int, text: str = "", voice: dict | None = None, replied_to: int = 0) -> list[dict]:
    """The replies to one message or button tap."""
    owners = telegram_owners()
    if not owners:
        return [service.text(f"Your Telegram ID is {person}. Put TELEGRAM_OWNER_ID={person} in .env and restart.")]
    is_owner = str(person) in owners
    switch = "TELEGRAM_OPEN_SHOP" if _bot == "shop" else "TELEGRAM_OPEN_POSTER"
    opened = os.environ.get(switch, "").strip().lower() == "true"
    helper = _bot == "poster" and str(person) in re.split(r"[,\s]+", os.environ.get("TELEGRAM_POSTER_IDS", ""))
    if not (is_owner or opened or helper):
        return [service.text(f"Sorry, this is not open to you yet. Your Telegram ID is {person}.")]
    command = text.strip().lower()
    start = command == "/start"
    if command == "/start manage":  # arrived by the "Manage store" button in the shop
        command = "manage"
    with Session() as db:
        user = _store_owner(db)
        if not user:
            log.error("No active owner account")
            return []
        if _bot == "poster":
            visiting = not (is_owner or helper)  # the public demo
            if visiting:
                user = demo.visitor(db, f"tg-{person}", user.store_id)
                if start or command.lstrip("/") in ("items", "help", "hi", "hello"):
                    return [service.text(demo.welcome(db, user.store_id)),
                            manage.reply(user.store_id, f"tg-{person}")]
            if start:
                return [service.text(WELCOME), *([manage.reply(user.store_id, f"tg-{person}")] if is_owner else [])]
            if command.lstrip("/") in manage.COMMANDS:
                if not (is_owner or visiting):  # a helper may make posters, not change the store
                    return [service.text("Only the store owner can update products.")]
                return [manage.reply(user.store_id, f"tg-{person}")]
            who = {"user_id": user.id, "store_id": user.store_id, "role": "owner", "person": f"tg-{person}"}
            reply_to = service.sent_file(f"tg:{chat}:{replied_to}")
            if visiting:
                who["demo"] = True
            replies = (_poster_voice(db, who, voice, reply_to) if voice
                       else service.handle(db, who, text[:300], reply_to))
            if visiting and any(r.get("text", "").startswith("I could not find") for r in replies):
                replies = [*replies, service.text(demo.NOTICE)]
            return replies
        user, customer = shopper(db, person)
        if voice:
            if voice.get("duration", 0) > 30 or not shop.ai.voice_available():
                return [service.text("Please send a voice note of up to 30 seconds, or type it.")]
            return shop.handle_voice(db, user.store_id, customer, _download(voice["file_id"]), "audio/ogg")
        if command in ("browse", "browse items") and (url := web.link(user.store_id, customer)):
            return [{"type": "link", "text": "Pick your items and send them as one order.", "url": url}]
        return shop.handle(db, user.store_id, customer, "hi" if start else text[:1000])


def _store_owner(db) -> User | None:
    email = os.environ.get("TELEGRAM_OWNER_EMAIL", "").strip() or "owner@store.local"
    return db.scalar(select(User).where(User.email == email, User.role == "owner", User.is_active))


def shopper(db, person: int) -> tuple[User, str] | None:
    """Whose shop this person buys from, and what they are called there."""
    is_owner = str(person) in telegram_owners()
    opened = os.environ.get("TELEGRAM_OPEN_SHOP", "").strip().lower() == "true"
    if not (is_owner or opened) or not (user := _store_owner(db)):
        return None
    if not is_owner and demo.is_open():  # their own demo shop, which they also manage
        user = demo.visitor(db, f"tg-{person}", user.store_id)
    return user, f"test-tg-{person}" if is_owner else f"tg-{person}"


def _keep_voice(person: int, voice: dict) -> str:
    """The line recorded for a voice note, saving the sound itself while chats are recorded."""
    name = ""
    if chatlog.on() and voice.get("duration", 0) <= 120:
        try:
            name = chatlog.keep_audio(_bot, person, _download(voice["file_id"]))
        except Exception as error:  # the address contains the token, so only the type is logged
            log.warning("Could not fetch a voice note: %s", type(error).__name__)
    return f"[voice note: {name}]" if name else "[voice note]"


def handle_update(update: dict) -> None:
    if tap := update.get("callback_query"):
        _call("answerCallbackQuery", {"callback_query_id": tap["id"]})
        message, person, content = tap["message"], tap["from"]["id"], {"text": tap["data"]}
    else:
        message = update.get("message")
        if not message or not ({"text", "voice"} & message.keys()):
            return
        person = message["from"]["id"]
        content = {"text": message.get("text", ""), "voice": message.get("voice"),
                   "replied_to": message.get("reply_to_message", {}).get("message_id", 0)}
    if message["chat"]["type"] != "private":
        return
    chat = message["chat"]["id"]
    name = str((tap or message)["from"].get("first_name", ""))[:60]
    heard = content.get("text") or (_keep_voice(person, content["voice"]) if content.get("voice") else "")
    chatlog.record(_bot, person, name, "user", heard)  # what a voice note said is in the reply
    replies = answer(chat, person, **content)
    if chatlog.on() and heard.startswith("/start"):
        replies = [*replies, service.text(chatlog.NOTICE)]
    for reply in replies:
        chatlog.record(_bot, person, name, "bot", chatlog.said(reply))
        _send(chat, reply)


def show_shop_button() -> None:
    """A Shop button that stays beside the message box, for customers who would rather tap than type."""
    if url := web.menu_url():
        try:
            _call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "🛒 Shop", "web_app": {"url": url}}})
        except Exception as error:  # the chat works without it
            log.warning("No Shop button: %s", type(error).__name__)


def main(bot: str = "poster") -> None:
    global _bot
    _bot = bot
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    log.info("Telegram %s bot: listening", bot)
    if bot == "shop":
        show_shop_button()
    offset = 0
    while True:
        try:
            updates = _call("getUpdates", {"offset": offset, "timeout": 50})
        except Exception as error:  # the web address contains the token, so only the type is logged
            log.warning("Telegram unreachable: %s %s", type(error).__name__, getattr(error, "code", ""))
            time.sleep(5)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            try:
                handle_update(update)
            except Exception as error:
                log.error("Telegram message failed: %s %s", type(error).__name__, getattr(error, "code", ""))


if __name__ == "__main__":
    main(*sys.argv[1:2])
