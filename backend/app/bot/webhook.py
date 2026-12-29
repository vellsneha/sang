"""The only part meant to be reachable from the internet, on its own port.

It accepts messages that Meta has signed and that come from the owner's number.
Everything else is ignored. The web app and its login are not served here."""

import hashlib
import hmac
import json
import logging
import os
import re
import urllib.error
from collections import OrderedDict

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from sqlalchemy import select

from app.bot import service, whatsapp
from app.core.config import VAR_DIR
from app.db.core import Session
from app.db.models_core import User

log = logging.getLogger("uvicorn.error")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
_seen: OrderedDict[str, None] = OrderedDict()  # Meta repeats deliveries


def _setting(name: str) -> str:
    return os.environ.get(name, "").strip()


@app.get("/webhook")
def verify(request: Request):
    """Meta's one-time check that this address is ours."""
    q, token = request.query_params, _setting("WHATSAPP_VERIFY_TOKEN")
    if not token or q.get("hub.mode") != "subscribe" or not hmac.compare_digest(
            q.get("hub.verify_token", "").encode(), token.encode()):
        raise HTTPException(403)
    return Response(q.get("hub.challenge", ""), media_type="text/plain")


def _signed(body: bytes, header: str) -> bool:
    secret = _setting("WHATSAPP_APP_SECRET")
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(header.encode(), expected.encode())


def reply(sender: str, text: str, replied_to: str = "") -> None:
    try:
        with Session() as db:
            user = db.scalar(select(User).where(
                User.email == (_setting("WHATSAPP_OWNER_EMAIL") or "owner@store.local"),
                User.role == "owner", User.is_active))
            if not user:
                log.error("WhatsApp: no active owner account")
                return
            who = {"user_id": user.id, "store_id": user.store_id, "role": "owner"}
            replies = service.handle(db, who, text, service.sent_file(replied_to))
        for item in replies:
            if item["type"] == "text":
                whatsapp.send(sender, "text", {"body": item["text"]})
            else:
                media = whatsapp.upload(VAR_DIR / "bot" / item["file"])
                if sent := whatsapp.send(sender, item["type"], {"id": media}):
                    service.remember_sent(sent, item["file"])
    except urllib.error.HTTPError as error:
        log.error("WhatsApp refused a reply: %s %s", error.code, error.read()[:500])
    except Exception:
        log.exception("WhatsApp reply failed")


@app.post("/webhook")
async def receive(request: Request, tasks: BackgroundTasks):
    body = await request.body()
    if not _signed(body, request.headers.get("x-hub-signature-256", "")):
        raise HTTPException(403)
    owner = re.sub(r"\D", "", _setting("WHATSAPP_OWNER_NUMBER"))
    for entry in json.loads(body).get("entry", []):
        for change in entry.get("changes", []):
            # Kinds only, never numbers or words: enough to see whether Meta is delivering.
            kinds = [m.get("type") for m in change.get("value", {}).get("messages", [])]
            log.info("WhatsApp: %s event, messages: %s", change.get("field"), kinds or "none")
            for message in change.get("value", {}).get("messages", []):
                if not owner or message.get("from") != owner:
                    log.info("WhatsApp: ignored a message from another number")
                    continue
                if message.get("type") != "text" or message["id"] in _seen:
                    continue
                _seen[message["id"]] = None
                while len(_seen) > 500:
                    _seen.popitem(last=False)
                # Drawing takes a few seconds, so answer Meta first.
                tasks.add_task(reply, owner, message["text"]["body"][:300],
                               message.get("context", {}).get("id", ""))
    return {"ok": True}
