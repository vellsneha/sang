"""The in-app test chat. WhatsApp itself is not connected."""

import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.bot import service
from app.core import identity
from app.core.config import VAR_DIR
from app.db.core import session

router = APIRouter(prefix="/api/bot")
TYPES = {".png": "image/png", ".webp": "image/webp", ".mp3": "audio/mpeg"}


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=300)
    reply_to: str = Field("", max_length=60)  # the poster file being replied to


@router.post("/message")
def message(body: Message, who=Depends(identity.require_owner), db: Session = Depends(session)):
    return {"replies": service.handle(db, who, body.text, body.reply_to)}


@router.get("/files/{name}")
def file(name: str, who=Depends(identity.require_owner)):
    path = VAR_DIR / "bot" / name
    if not re.fullmatch(rf"{who['store_id']}-[0-9a-f]{{32}}\.(png|webp|mp3)", name) or not path.exists():
        raise HTTPException(404, "Not found")
    return FileResponse(path, media_type=TYPES[path.suffix])
