"""The only place allowed to call an external service.

The provider receives a BackgroundRequest and nothing else: fixed choices only,
with no free text, product names or prices. The prompt is built here from
constants, so nothing typed or imported can reach it."""

import base64
import json
import os
import ssl
import urllib.error
import urllib.request
from typing import Literal

import certifi
from pydantic import BaseModel, ConfigDict

Style = Literal["clean", "festive", "fresh", "sankranti", "ramadan", "diwali"]
Objective = Literal["weekly_savings", "monthly_savings", "festival", "category"]
Format = Literal["status", "square", "landscape"]

MODEL = "gemini-3.1-flash-image"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
ASPECT = {"status": "9:16", "square": "1:1", "landscape": "16:9"}
# style -> (occasion wording, border motifs)
THEMES = {
    "clean": ("everyday offers", "simple green leaves and gold lines"),
    "festive": ("festival season", "marigold garlands, lamps and rangoli"),
    "fresh": ("fresh groceries", "green leaves, grains and spice bowls"),
    "sankranti": ("Sankranti harvest festival", "marigold, mango leaf and kite"),
    "ramadan": ("Ramadan", "crescent moon, lantern and geometric arch"),
    "diwali": ("Diwali", "diya lamps, marigold and rangoli"),
}


class BackgroundRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    style: Style
    format: Format


class ProviderError(Exception):
    pass


def payload(request: BackgroundRequest, design: str = "") -> dict:
    """`design` is the owner's description of the decoration, letters only."""
    occasion, motifs = THEMES[request.style]
    if design:
        occasion = "special offers" if request.style == "clean" else occasion
        motifs = f"{design} themed"
    prompt = (f"A poster background made by a skilled graphic designer for an Indian {occasion} grocery sale. "
              "Flat hand-illustrated screen-print style: clean shapes, confident outlines, slight paper grain. "
              "Very eye-catching, saturated, high-contrast colours, two or three main colours. Balanced, moderate "
              f"detail: a few large {motifs} elements arranged tastefully around the edges, with open areas of solid "
              "colour between them; neither bare nor crowded. Not photorealistic, no 3D rendering, no glossy shine, "
              "no glow, bokeh or sparkles, no intricate filigree. In the middle, one large plain warm cream "
              "rectangle with a thin frame, completely empty, covering about 82 percent of the width and 86 percent "
              "of the height, so the decorated border is medium-narrow. Decoration only outside that rectangle. "
              "No text, no letters, no numbers, no products, "
              "no logos, no people.")
    return {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"],
                                 "imageConfig": {"aspectRatio": ASPECT[request.format], "imageSize": "1K"}}}


def generate(body: dict) -> tuple[bytes, str]:
    """Return (image bytes, file extension)."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ProviderError("No GEMINI_API_KEY is set in .env")
    request = urllib.request.Request(URL, json.dumps(body).encode(),
                                     {"content-type": "application/json", "x-goog-api-key": key})
    try:
        # Python from python.org does not use the macOS certificate store.
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(request, timeout=180, context=context) as response:
            data = json.load(response)
        for part in data["candidates"][0]["content"]["parts"]:
            if "inlineData" in part:
                kind = {"image/jpeg": "jpg", "image/png": "png"}[part["inlineData"]["mimeType"]]
                return base64.b64decode(part["inlineData"]["data"]), kind
    except urllib.error.HTTPError as error:
        reasons = {402: "the account has no credit", 429: "too many requests; try later"}
        reason = reasons.get(error.code, f"error {error.code}")
        raise ProviderError(f"Gemini refused: {reason}") from None
    except (urllib.error.URLError, TimeoutError):
        raise ProviderError("Could not connect to Gemini. Check the internet connection and try again.") from None
    except (KeyError, IndexError, ValueError):
        pass
    raise ProviderError("Gemini replied without an image. Try again.")
