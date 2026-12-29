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
UNITS = {"g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
         "kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg", "kilogram": "kg", "kilograms": "kg",
         "ml": "ml", "l": "l", "lt": "l", "ltr": "l", "litre": "l", "liter": "l", "litres": "l", "liters": "l"}
SIZE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(" + "|".join(sorted(UNITS, key=len, reverse=True)) + r")\b")
PRICE = re.compile(r"(?:(?:₹|\brs\b\.?|\bat\b|\bfor\b)\s*)*\b(\d+(?:\.\d{1,2})?)(?:\s*(?:rs\b\.?|rupees\b|/-))?")


# Occasions with no built-in theme: the heading to print and the background to draw.
OCCASIONS = {
    r"new\s*years?(?:'s)?": ("Happy New Year", "new year celebration with fireworks, confetti and gold sparkles"),
    r"christmas|xmas": ("Merry Christmas", "christmas with snow, pine leaves and red ribbons"),
    r"holi": ("Happy Holi", "holi with bright splashes of colour powder"),
    r"ugadi": ("Happy Ugadi", "ugadi with mango leaf garlands and neem flowers"),
    r"dussehra|dasara": ("Happy Dussehra", "dussehra with marigold garlands and warm lamps"),
}
TOP = re.compile(r"\btop\s*-?\s*(\d{1,3})\b|\b(\d{1,3})\s+(?:(?:best[- ]?selling|top)\s+)?(?:items|products)\b",
                 re.IGNORECASE)


def top_count(message: str) -> int:
    """How many best sellers are asked for, as in "top 10 items". 0 when none."""
    found = TOP.search(message)
    return int(found[1] or found[2]) if found else 0


def occasion(message: str) -> tuple[str, str, str]:
    """(heading, background, the message without the occasion). Empty when there is none."""
    for pattern, (headline, design) in OCCASIONS.items():
        whole = rf"(?:\b(?:in|with|for)\s+)?(?:a\s+)?\b(?:{pattern})\b(?:\s+(?:theme|style|design))?"
        if re.search(whole, message, re.IGNORECASE):
            return headline, design, " ".join(re.sub(whole, " ", message, flags=re.IGNORECASE).split())
    return "", "", message


def price_list(message: str) -> list[Decimal] | None:
    """Several prices sent together. None when the message is something else."""
    text = re.sub(r"(?m)^\s*\d{1,2}[.)]\s+(?=[₹\d]|[Rr]s)", "", message)  # "1. 46" numbering
    text = re.sub(r"(?i)rupees|rs\.?|₹|/-", " ", text)
    if not re.fullmatch(r"[\d.,;\s]+", text):
        return None
    return [Decimal(n) for n in re.findall(r"\d+(?:\.\d{1,2})?", text)]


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
