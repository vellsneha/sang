"""A record of what is said to the Telegram bots, kept only while CHAT_LOG=true.

One file a day in var/chatlog, one line for each message, and the voice notes themselves in var/chatlog/audio,
because a transcript can be wrong. All removed after 30 days. Links are never recorded, because each one carries
a key to somebody's page."""

import json
import logging
import os
import time
from datetime import datetime

from app.core.config import VAR_DIR

log = logging.getLogger("uvicorn.error")
KEEP_DAYS = 30
NOTICE = "Please note: chats and voice notes sent to this bot are kept for up to 30 days, to improve it."


def on() -> bool:
    return os.environ.get("CHAT_LOG", "").strip().lower() == "true"


def said(reply: dict) -> str:
    """A reply as one readable piece of text."""
    if "text" not in reply:
        return f"[{reply['type']}]"
    choices = [r["title"] for r in reply.get("rows", [])] + [b["title"] for b in reply.get("buttons", [])]
    return reply["text"] + (f" [{' | '.join(choices)}]" if choices else "")


def record(bot: str, person: int, name: str, who: str, text: str) -> None:
    """`who` is "user" or "bot". A failure here never stops a reply."""
    if not on():
        return
    try:
        folder = VAR_DIR / "chatlog"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        for old in [*folder.glob("*.jsonl"), *folder.glob("audio/*.ogg")]:
            if time.time() - old.stat().st_mtime > KEEP_DAYS * 86400:
                old.unlink(missing_ok=True)
        now = datetime.now()
        line = json.dumps({"at": now.isoformat(timespec="seconds"), "bot": bot, "id": person, "name": name,
                           "from": who, "text": text}, ensure_ascii=False)
        path = folder / f"{now:%Y-%m-%d}.jsonl"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            out.write(line + "\n")
    except OSError as error:
        log.warning("Could not record a message: %s", type(error).__name__)


def keep_audio(bot: str, person: int, audio: bytes) -> str:
    """Save a voice note. Returns its file name, or "" when nothing was saved."""
    if not on():
        return ""
    try:
        folder = VAR_DIR / "chatlog" / "audio"
        folder.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        folder.mkdir(mode=0o700, exist_ok=True)
        name = f"{datetime.now():%Y-%m-%d_%H-%M-%S-%f}_{bot}_{int(person)}.ogg"
        with os.fdopen(os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
            out.write(audio)
        return name
    except OSError as error:
        log.warning("Could not keep a voice note: %s", type(error).__name__)
        return ""
