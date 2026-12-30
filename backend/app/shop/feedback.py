"""Keep what a customer wants the owner to know, and tell the owner."""

import logging
import os
import time
from collections import defaultdict

from sqlalchemy.orm import Session

from app.core.config import telegram_owners
from app.db.models_core import Feedback

log = logging.getLogger("uvicorn.error")
PER_HOUR = 5
_recent: dict[str, list[float]] = defaultdict(list)


def tell_owner(message: str) -> None:
    """A Telegram message from the poster bot, which only the store uses."""
    for owner in telegram_owners():
        tell(int(owner), message)


def tell(chat: int, message: str) -> None:
    if not os.environ.get("TELEGRAM_BOT_TOKEN"):
        return
    try:
        from app.bot import telegram

        telegram._call("sendMessage", {"chat_id": chat, "text": message}, bot="poster")
    except Exception as error:  # it is saved either way
        log.warning("Could not send the alert: %s", type(error).__name__)


def save(db: Session, store_id: int, customer: str, name: str, message: str) -> bool:
    """False when this customer has sent too many in the last hour."""
    recent = _recent[customer] = [t for t in _recent[customer] if time.time() - t < 3600]
    if len(recent) >= PER_HOUR:
        return False
    note = Feedback(store_id=store_id, customer=customer, customer_name=name or "Customer", message=message[:1000])
    db.add(note)
    db.commit()
    recent.append(time.time())
    tell_owner(f"Customer message #{note.id} from {note.customer_name}:\n\n{note.message}")
    return True
