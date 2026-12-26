"""Read a short message such as "sugar 1kg 50, sankranti". Runs locally."""

import re
from decimal import Decimal
from typing import NamedTuple

THEME_WORDS = {
    "clean": "clean", "simple": "clean", "fresh": "fresh", "festive": "festive", "festival": "festive",
    "sankranti": "sankranti", "sankranthi": "sankranti", "pongal": "sankranti", "ramadan": "ramadan",
    "ramzan": "ramadan", "eid": "ramadan", "diwali": "diwali", "deepavali": "diwali",
}
LANGUAGE_WORDS = {"english": "en", "telugu": "te", "hindi": "hi"}
UNITS = {"g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g", "kg": "kg", "kgs": "kg", "ml": "ml",
         "l": "l", "lt": "l", "ltr": "l", "litre": "l", "liter": "l"}
SIZE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(" + "|".join(sorted(UNITS, key=len, reverse=True)) + r")\b")
PRICE = re.compile(r"(?:(?:₹|\brs\b\.?|\bat\b|\bfor\b)\s*)*\b(\d+(?:\.\d{1,2})?)(?:\s*(?:rs\b\.?|rupees\b|/-))?")


class Request(NamedTuple):
    words: list[str]
    size: str  # "1kg", or "" when none was given
    price: Decimal | None
    style: str
    language: str


def size_key(text: str) -> str:
    """"1 KG" and "1kg" are the same pack."""
    found = SIZE.search(text.lower())
    return f"{Decimal(found[1]).normalize():f}{UNITS[found[2]]}" if found else ""


def parse(message: str) -> Request:
    item, _, description = message.lower().strip().partition(",")
    style, language = "clean", "en"
    for word in re.findall(r"[a-z]+", f"{item} {description}"):
        style = THEME_WORDS.get(word, style)
        language = LANGUAGE_WORDS.get(word, language)
    item = " ".join(w for w in item.split() if w not in THEME_WORDS and w not in LANGUAGE_WORDS)
    size = size_key(item)
    item = SIZE.sub(" ", item, count=1)
    price = None
    if found := list(PRICE.finditer(item)):  # the last number is the price
        last = found[-1]
        price = Decimal(last[1])
        item = item[:last.start()] + item[last.end():]
    return Request(re.findall(r"[a-z0-9]+", item), size, price, style, language)
