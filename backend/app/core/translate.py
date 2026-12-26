"""Translate the app's own English replies with Sarvam.

Prices, numbers, product names (written in capitals) and anything listed in
`keep` are replaced by placeholders before sending and put back afterwards. If a
placeholder does not come back intact, the English text is used."""

import json
import logging
import os
import re
import ssl
import urllib.request
from functools import lru_cache

import certifi

log = logging.getLogger("uvicorn.error")
URL = "https://api.sarvam.ai/translate"
# Each language under its own name, as a customer would look for it.
LANGUAGES = {"en": "English", "hi": "हिन्दी", "te": "తెలుగు", "ta": "தமிழ்", "kn": "ಕನ್ನಡ", "ml": "മലയാളം",
             "mr": "मराठी", "bn": "বাংলা", "gu": "ગુજરાતી", "pa": "ਪੰਜਾਬੀ", "od": "ଓଡ଼ିଆ", "ur": "اردو",
             "as": "অসমীয়া", "ne": "नेपाली", "kok": "कोंकणी", "mai": "मैथिली", "doi": "डोगरी", "sa": "संस्कृतम्",
             "brx": "बर’", "ks": "کٲشُر", "sd": "سنڌي", "sat": "ᱥᱟᱱᱛᱟᱲᱤ", "mni": "ꯃꯩꯇꯩꯂꯣꯟ"}
_COLLOQUIAL = {"hi", "te", "ta", "kn", "ml", "mr", "bn", "gu", "pa", "od"}  # the rest only have a formal model
_SCRIPTS = {"hi": "\u0900-\u097f", "bn": "\u0980-\u09ff", "pa": "\u0a00-\u0a7f", "gu": "\u0a80-\u0aff",
            "od": "\u0b00-\u0b7f", "ta": "\u0b80-\u0bff", "te": "\u0c00-\u0c7f", "kn": "\u0c80-\u0cff",
            "ml": "\u0d00-\u0d7f", "ur": "\u0600-\u06ff", "sat": "\u1c50-\u1c7f", "mni": "\uabc0-\uabff"}
_PRODUCT = r"\b[A-Z][A-Z0-9&'\-]+(?:[ .&\-]+[A-Z0-9&'\-]+)*(?:\s*\d+(?:\.\d+)?\s*(?:kg|g|ml|l)\b)?"
_NUMBER = r"(?:₹\s?)?\d+(?:[.,:/]\d+)*"


def script_of(text: str) -> str:
    """The language whose script the text uses, or "" for Latin letters."""
    for code, block in _SCRIPTS.items():
        if re.search(f"[{block}]", text):
            return code
    return ""


@lru_cache(maxsize=2000)  # the same sentences come up again and again
def _ask(text: str, language: str) -> str:
    body = {"input": text, "source_language_code": "en-IN", "target_language_code": f"{language}-IN",
            "model": "mayura:v1", "mode": "modern-colloquial"}
    if language not in _COLLOQUIAL:
        body.update(model="sarvam-translate:v1", mode="formal")
    request = urllib.request.Request(URL, json.dumps(body).encode(), {
        "content-type": "application/json", "api-subscription-key": os.environ["SARVAM_API_KEY"]})
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=15, context=context) as response:
        return json.load(response)["translated_text"]


def _mask(line: str, pattern: str) -> tuple[str, list[str]]:
    """Swap everything that must not leave for [0], [1], …"""
    held: list[str] = []

    def hold(match):
        held.append(match[0])
        return f"[{len(held) - 1}]"

    return re.sub(pattern, hold, line), held


def translate(text: str, language: str, keep: tuple[str, ...] = ()) -> str:
    if (language not in LANGUAGES or language == "en" or not os.environ.get("SARVAM_API_KEY")
            or script_of(text)):
        return text
    pattern = "|".join([re.escape(k) for k in keep if k] + [_PRODUCT, _NUMBER])
    lines = []
    for line in text.split("\n"):
        masked, held = _mask(line, pattern)
        if not re.search(r"[A-Za-z]", masked):
            lines.append(line)
            continue
        try:
            done = _ask(masked, language)
            if sorted(re.findall(r"\[(\d+)\]", done)) != sorted(str(i) for i in range(len(held))):
                return text
        except Exception as error:
            log.warning("Translation unavailable: %s %s", type(error).__name__, getattr(error, "code", ""))
            return text
        lines.append(re.sub(r"\[(\d+)\]", lambda m, held=held: held[int(m[1])], done))
    return "\n".join(lines)
