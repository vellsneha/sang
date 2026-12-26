"""Turn POS billing names into names fit for a poster.

A trailing number is removed when it is a price or billing code: the name
already states a size, it follows another number, it is not a usual pack size,
or it repeats the MRP. Usual sizes ("MAGGI 400"), "RS 10" pack names and cashew
grades ("KAJU 210") are kept. A small number equal to the MRP becomes "RS n".
"""

import re
from decimal import Decimal

SPELLING = {
    r"MAAGG?I": "MAGGI", r"RED ?LABLE|REDLABEL": "RED LABEL", r"AIREL|AREAL|ARAEL": "ARIEL",
    r"SURF EXEL": "SURF EXCEL", r"LIFEBOUY": "LIFEBUOY", r"CLINICK": "CLINIC", r"CHOCLATE": "CHOCOLATE",
    r"ROSTED": "ROASTED", r"WISPER": "WHISPER", r"AASHIRVIAAD ?": "AASHIRVAAD ", r"SUN SILK": "SUNSILK",
    r"SAMLL": "SMALL", r"JERCY": "JERSEY", r"YELLO": "YELLOW", r"DALL": "DAL", r"GOLDDROP": "GOLD DROP",
    r"GROUNDNUTOIL": "GROUNDNUT OIL",
}
UNIT = r"(?:KG|G|ML|L)"
UNIT_SPELLINGS = [(r"KGS?", "KG"), (r"GRMS?|GMS?|GR|G", "G"), (r"LTRS?|LT|LI|L", "L"), (r"ML", "ML")]
NUMBER = r"\d+(?:\.\d+)?"
USUAL_SIZES = {20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 100, 110, 120, 125, 150, 160,
               175, 180, 200, 225, 250, 300, 325, 330, 340, 350, 360, 375, 400, 425, 450, 500, 600, 650,
               700, 750, 800, 850, 900, 950, 1000, 2000, 5000}
ROUND_SIZES = {50, 100, 200, 250, 500, 1000}  # kept even when they equal the MRP
CASHEW_GRADES = {180, 210, 240, 320, 400, 450}


def _lone_number(head, number, mrp):
    """Decide about a trailing number in a name that states no size."""
    name = f"{head} {number}"
    value = Decimal(number)
    if re.search(r"\b(IN|NO|NO\.|X)$|\bRS\.?( ?\d+)?$|[+*/&]$", head) or not re.search("[A-Z]{2}", head):
        return name
    if "KAJU" in head and value in CASHEW_GRADES:
        return name
    if re.search(r"(?<!NO)\s\d$", head) and value >= 20:  # "... GARLIC 1 300"
        return head
    if mrp is not None and value == Decimal(mrp):
        if value <= 20:
            return f"{head} RS {number}"
        return name if value in ROUND_SIZES else head
    if value < 20 or value in USUAL_SIZES:  # "SPRITE 1.25", "GILLETTE 7", "MAGGI 400"
        return name
    return head


def clean_name(name, mrp=None):
    text = " ".join(name.upper().split())
    for wrong, right in SPELLING.items():
        text = re.sub(rf"\b(?:{wrong})(?![A-Z])", right, text)
    text = re.sub(r"\bI ?KG\b", "1 KG", text)
    # "500GMS" -> "500 G", "1LTR" -> "1 L"
    for spellings, unit in UNIT_SPELLINGS:
        text = re.sub(rf"(?<![A-Z])({NUMBER})\s*(?:{spellings})(?![A-Z])", rf"\1 {unit}", text)
    text = re.sub(r"\s*\bMRP\b\s*\d*", "", text)
    text = re.sub(r"(?<![\d/])1/2 KG\b", "500 G", text)
    text = re.sub(r"(?<![\d/])1/4 KG\b", "250 G", text)

    sized = re.search(rf"\d {UNIT}(?![A-Z])", text)
    # Not "+ 1" (free item), "3 IN 1", or a "RS 10" pack name with no size.
    tail = re.search(rf"^(.*?[^+*/&\s])\s+({NUMBER})$", text)
    if tail:
        head, number = tail[1], tail[2]
        protected = re.search(r"\b(IN|NO|NO\.|X)$", head) or (re.search(r"\bRS\.?$", head) and not sized)
        two_numbers = re.search(r"\s(\d{2,})$", head) and len(number) >= 2 and not re.search(r"\bRS\.? \d+$", head)
        if not protected and (sized or two_numbers or head.endswith("LOOSE") or ("." in number and re.search(r"\d", head))):
            text = re.sub(r"\s+RS\.?$", "", head)
        elif not sized:
            text = _lone_number(head, number, mrp)

    text = re.sub(r"\(\s*", "(", re.sub(r"\s*\)", ")", text))
    text = re.sub(r"(?<=[A-Z0-9])\(", " (", text)
    return " ".join(text.split()).strip(" .,-_\\/[")


def split_pack(name):
    """Separate the pack size from a cleaned name: ("TEJ 500 ML") -> ("TEJ", "500 ML").

    Combos and multipacks ("50+10 G", "4*75 G", two sizes) are left alone,
    because no single pack size would be true for them.
    """
    found = list(re.finditer(rf"(?<![\d.])({NUMBER}) (KG|G|ML|L|PCS)(?![A-Z])", name))
    limits = {"KG": 50, "L": 30, "G": 25000, "ML": 25000, "PCS": 1000}  # above this is a typing error
    if len(found) != 1 or "+" in name or not 0 < Decimal(found[0][1]) <= limits[found[0][2]]:
        return name, ""
    before, after = name[:found[0].start()], name[found[0].end():]
    if re.search(r"(?:[*/]|\d ?X)\s*$", before) or re.match(r"\s*[*/X] ?\d", after):
        return name, ""
    rest = re.sub(r"\(\s*\)", " ", f"{before} {after}")
    rest = " ".join(rest.split()).strip(" .,-_/")
    if not re.search("[A-Z]{2}", rest):
        return name, ""
    return rest, found[0][0]
