"""Spoken replies for customers, made by Sarvam. Prices and the customer's name
are taken out first: the voice says they are in the written message."""

import base64
import json
import logging
import os
import re
import ssl
import urllib.request

import certifi

from app.core.translate import translate

log = logging.getLogger("uvicorn.error")
URL = "https://api.sarvam.ai/text-to-speech"
LANGUAGES = {"en", "hi", "te", "ta", "kn", "ml", "mr", "bn", "gu", "pa", "od"}  # what the voice can speak
_MONEY = r":?\s*₹\s?\d+(?:,\d+)*(?:\.\d+)?(?: per kg)?"
NOTE = "The prices are in the written message."


def script(replies: list[dict], name: str = "") -> str:
    """What to say, from the English replies."""
    lines, priced = [], False
    for reply in replies:
        for line in reply["text"].split("\n"):
            if "₹" in line:
                priced = True
                line = "" if line.startswith("Total") else re.sub(_MONEY, "", line)
            if name:
                line = line.replace(f", {name}", "").replace(name, "")
            lines.append(line.strip(" ·,"))
        lines += [row["title"] for row in reply.get("rows", [])[:5]]
    return "\n".join(line for line in lines + ([NOTE] if priced else []) if line)


def speak(text: str, language: str) -> bytes | None:
    """An MP3 of the text in the customer's language, or None."""
    key = os.environ.get("SARVAM_API_KEY")
    if not key or language not in LANGUAGES or not text:
        return None
    said = translate(text, language)
    if language != "en" and said == text:
        return None  # not translated: better silent than the wrong language
    body = {"text": said[:2500], "language_code": f"{language}-IN", "model": "bulbul:v3", "speaker": "priya",
            "output_audio_codec": "mp3"}
    request = urllib.request.Request(URL, json.dumps(body).encode(),
                                     {"content-type": "application/json", "api-subscription-key": key})
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(request, timeout=30, context=context) as response:
            return base64.b64decode("".join(json.load(response)["audios"]))
    except Exception as error:
        log.warning("Voice reply unavailable: %s %s", type(error).__name__, getattr(error, "code", ""))
        return None
