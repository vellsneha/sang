"""Clean the POS "Stock Status Report (Department)" export (.chr).

Usage: python3 scripts/clean_stock.py stockstatus.chr data/cleaned

The export is a printed report saved as CSV: every line repeats the page
headers and totals around a single item. One line is one PLU (an MRP batch);
several PLUs share a SKU.

Category, brand and pack size are inferred from the item name and must be
reviewed by the owner. The export has no cost, selling price or sales data.
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

FIELDS = "dept sku plu ean name group rack rack2 mbq mrp qoh".split()

# First match wins, so specific product types come before ingredient words
# ("COCONUT OIL SOAP" is personal care, not cooking oil).
CATEGORY_RULES = [
    ("Non-grocery / service", r"CARRY BAG|RECHARGE|PAPER PLATE|PLATE\b"),
    ("Fresh produce and eggs", r"EGGS?\b|ONION\b(?!.*(CHIPS|MASALA|POWDER))|POTATO\b(?!.*CHIPS)|BANANA\b(?!.*CHIPS)"),
    ("Cooking oils", r"RAJNI (?:GOLD|PAMOIL)|GROUND ?NUT ?OIL|GINGELLY|PALMOLINE|SUNDROP|NATURR?ALLE|KERA\b"),
    ("Personal care", r"NO ?1 SANDAL|MACH[- ]?3"),
    ("Household cleaning", r"GOOD ?NIGHT|EXO\b|GARBAGE"),
    ("Baby care", r"PAMPERS|HUGGIES|MAMY ?POKO|DIAPER|CERELAC|NAN PRO|LACTOGEN|BABY"),
    ("Personal care", r"SOAP|SHAMPOO|SHAMP\b|SUNSILK|CLINIC|CLINICK|PANTENE|DOVE|LUX|SANTOOR|PEARS|CINTHOL|LIFEB\w+|MEDIMIX|MYSORE SANDAL|REXONA|COLGATE|PEPSODENT|CLOSE ?UP|SENSODYNE|TOOTH|BRUSH|PASTE\b(?!.*(GINGER|GARLIC))|GILLETTE|RAZOR|SHAVING|PARACHUTE|HAIR|WHISPER|STAYFREE|SANITARY|DETTOL|MEERA|KARTHIKA|SUN SILK|CLINI\b|HEAD ?\*|COCOA GLOW|CHIK\b|HEAD ?&|TRESEMME|VEET"),
    ("Cosmetics", r"CREAM(?!.*BISCUIT)|FAIR ?& ?LOVELY|GLOW ?& ?LOVELY|PONDS|LAKME|TALC|POWDER PUFF|LOTION|VASELINE|NIVEA|HIMALAYA|GARNIER|FACE ?WASH|PERFUME|DEO\b|DEODORANT|FOGG|AXE|KAJAL|NAIL|BINDI"),
    ("Household cleaning", r"SURF|ARIEL|TIDE|RIN\b|WHEEL|DETERGENT|VIM|HARPIC|LIZOL|PHENYL|SCRUB\w*|COMFORT|DISH ?WASH|CLEAN\w*|ODONIL|ODOMOS|HIT\b|GOOD ?KNIGHT|ALL ?OUT|BROOM|MOP\b|SABENA|KLINOL"),
    ("Pooja and home", r"AGARBAT\w+|INCENSE|MANGALDEEP|CAMPHOR|KARPUR|DEEPAM|POOJA|MATCH ?BOX|CANDLE|BATTERY|INCENCE"),
    ("Snacks", r"BISCUIT|BIS\b|COOKIE|GOOD ?DAY|GOODAY|PARLE|OREO|HAPPY HAPPY|CAKE|BUN\b|CHIKI|CHIWDA|CHUDWA|CHUDVA|HIDE ?& ?SEEK|BAMBINO\w*|CHOC\w*|NUTRICHOICE|MEAL MAKER|CHIPS|KURKURE|NAMKEEN|MIXTURE|MURUKU|WAFER|CANDY|TOFFEE|LOLLIPOP|NOODLE\w*|MAGGI|MAAGI|YIPPEE|PASTA|VERMICELLI|SEMIYA"),
    ("Beverages", r"RED ?LAB(?:EL|LE)|TEA\b|COFFEE|COFFE|BRU|BOOST|HORLICKS|BOURNVITA|JUICE|DRINK|SHARBAT|RASNA|COLA|PEPSI|SODA|LIPTON"),
    ("Dairy", r"MILK|GHEE|BUTTER|CHEESE|PANEER|CURD|DALDA|AMUL SLICE|DAIRY WHITENER|EVERYDAY"),
    ("Spices and masala", r"MASALA|MIRCHI|CHILL?I|CHILL\b|MIRCH|(?:3|THREE) MANGO|CHILLY|DHANIA|AJWAN|SAMBAR\w*|TEJ ?PATH?A|THIL\b|MIR\b|AACHI|TURMERIC|HALDI|DHANIYA|CORIANDER|JEERA|CUMIN|PEPPER|ELACHI|CARDAMOM|CLOVE|LAVANG|HING|MUSTARD|RAI\b|METHI|SOMP|KASKAS|TAMARIND|GARLIC|GINGER|AJWAIN|SAUNF"),
    ("Sauces, pickles and ready mixes", r"SAUCE|KETCHUP|PICKLE|JAM\b|PAPAD|MIX\b|SOUP|KNORR|OATS|CHOCOS|CORN ?FLAKES|HONEY"),
    ("Dry fruits and nuts", r"KAJU|BADAM|ALMOND|PISTA|KISMIS|RAISIN|ANJEER|WALNUT|DATES|KAJOOR|CASHEW|GROUND ?NUT|COPRA|COCONUT"),
    ("Sugar and salt", r"SUGAR|SALT|JAGGERY|JAGARI|BELLAM|GUR\b|MISRI"),
    ("Cooking oils", r"OIL|PAMOIL|GOLD ?DROP|VANASPATI|SUNFLOWER|PALMOLEIN|FREEDOM|FORTUNE|SAFFOLA"),
    ("Pulses and lentils", r"DAL|DHAL|TOOR|MOONG|URAD|CHANA|RAJMA|KABULI|PEAS|LOBIA|GRAM\b"),
    ("Atta and flour", r"ATTA|MAIDA|RAVA|RAVVA|W RAVVA|IDLIRAWA|RAWA|BASIN\b|SOOJI|SUJI|BESAN|FLOUR|AASHIRVAAD"),
    ("Rice and grains", r"RICE|BASMATHI|MURMURA|ATUKULU|WHEAT|JAWAR\w*|JOWAR|RAGI|BAJRA|MILLET\w*|POHA|AVAL|SABUDHANA|SAGO"),
]
CATEGORY_RULES = [(c, re.compile(r"\b(?:%s)" % p)) for c, p in CATEGORY_RULES]

BRANDS = """AASHIRVAAD AACHI AMUL ARIEL AXE BOOST BOURNVITA BRITANNIA BRU CADBURY CINTHOL
COLGATE COMFORT DABUR DALDA DETTOL DOVE EASTERN EVEREST EVERYDAY FOGG FORTUNE FREEDOM
GARNIER GILLETTE GODREJ GOODKNIGHT HARPIC HIMALAYA HORLICKS KARTHIKA KISSAN KNORR KURKURE
LAKME LIFEBUOY LION LIPTON LIZOL LUX MAGGI MANGALDEEP MEDIMIX MEERA MTR NIVEA NYCIL ODONIL
OREO PAMPERS PANTENE PARACHUTE PARLE PATANJALI PEARS PEPSODENT PONDS PRIYA REXONA RIN
SAFFOLA SANTOOR SENSODYNE SUNFEAST SUNSILK SURF SURYA TATA TIDE TRESEMME VASELINE VEET
VIJAYA VIM WHEEL WHISPER YIPPEE""".split()
BRAND_ALIASES = {"MAAGI": "MAGGI", "LIFEBOUY": "LIFEBUOY", "CLINICK PLUS": "CLINIC PLUS",
                 "CLINIC PLUS": "CLINIC PLUS", "RED LABEL": "RED LABEL", "GOODAY": "BRITANNIA",
                 "GOOD DAY": "BRITANNIA"}
BRAND_RE = re.compile(r"\b(%s)\b" % "|".join(sorted([*BRANDS, *BRAND_ALIASES], key=len, reverse=True)))

PACK_RE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(KGS?|GMS?|G|ML|LTR|LT|L|PCS)(?![A-Z])")
UNITS = {"KG": ("g", 1000), "KGS": ("g", 1000), "GM": ("g", 1), "GMS": ("g", 1), "G": ("g", 1),
         "L": ("ml", 1000), "LT": ("ml", 1000), "LTR": ("ml", 1000), "ML": ("ml", 1), "PCS": ("pcs", 1)}


def number(text):
    text = text.strip().replace(",", "")
    value = Decimal(text.strip("()"))
    return -value if text.startswith("(") else value


def valid_barcode(code):
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(code[:-1])))
    return (10 - total % 10) % 10 == int(code[-1])


def category(name):
    return next((c for c, rule in CATEGORY_RULES if rule.search(name)), "Uncategorised")


def brand(name):
    match = BRAND_RE.search(name)
    return BRAND_ALIASES.get(match[1], match[1]) if match else ""


def pack(name):
    """Return (quantity, unit); blank when absent or ambiguous (e.g. 50+10G)."""
    found = PACK_RE.findall(name)
    if len(found) != 1 or "+" in name:
        return "", ""
    quantity, unit = found[0]
    base, factor = UNITS[unit]
    value = Decimal(quantity) * factor
    return (format(value.normalize(), "f"), base) if value > 0 else ("", "")


UNIT_WORDS = {"KGS": "KG", "GMS": "G", "GM": "G", "GRMS": "G", "GRM": "G", "GR": "G", "LTR": "L", "LT": "L"}
UNIT_RE = re.compile(r"(?<=\d)\s*(KGS|KG|GRMS|GRM|GMS|GM|GR|G|ML|LTR|LT|L)(?![A-Z])")


def name_key(name):
    """Return (name without spacing, punctuation or units; the units used)."""
    units = tuple(UNIT_WORDS.get(u, u) for u in UNIT_RE.findall(name))
    bare = UNIT_RE.sub(" ", name)
    # Keep characters that change meaning: 1+1, 4*75, 1.5, &.
    return re.sub(r"[^A-Z0-9+*&.]", "", bare).strip("."), units


def same_name(a, b):
    (key_a, units_a), (key_b, units_b) = name_key(a), name_key(b)
    return bool(key_a) and key_a == key_b and (not units_a or not units_b or units_a == units_b)


def find_duplicates(by_sku, names):
    """Split look-alike SKU pairs into safe merges and pairs the owner must check."""
    codes = {sku: {i["ean"] for i in g if valid_barcode(i["ean"])} for sku, g in by_sku.items()}
    mrps = {sku: (min(i["mrp"] for i in g), max(i["mrp"] for i in g)) for sku, g in by_sku.items()}
    blocks = defaultdict(set)
    for sku in by_sku:
        blocks["name", name_key(names[sku])[0]].add(sku)
        for code in codes[sku]:
            blocks["barcode", code].add(sku)

    safe, doubtful = {}, {}
    for (kind, value), skus in sorted(blocks.items()):
        if not value:
            continue
        ordered = sorted(skus)
        for i, a in enumerate(ordered):
            for b in ordered[i + 1:]:
                shared = codes[a] & codes[b]
                prices_overlap = mrps[a][0] <= mrps[b][1] and mrps[b][0] <= mrps[a][1]
                if same_name(names[a], names[b]) and (shared or prices_overlap):
                    safe[a, b] = "same item code and name" if shared else "same name, overlapping MRP"
                elif kind == "name":
                    doubtful[a, b] = "same name, MRP or unit differs"
    return safe, {pair: why for pair, why in doubtful.items() if pair not in safe}


def read_report(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for line, row in enumerate(csv.reader(handle), 1):
            start = row.index("QOH") + 1
            end = row.index("Group Wise Number Of SKUs :")
            if end - start != len(FIELDS):
                raise ValueError(f"line {line}: expected {len(FIELDS)} item fields, got {end - start}")
            item = dict(zip(FIELDS, (v.strip() for v in row[start:end])))
            item["name"] = " ".join(item["name"].upper().split())
            item["mrp"], item["qoh"] = number(item["mrp"]), number(item["qoh"])
            yield item


def write(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(source, out_dir):
    items = list(read_report(source))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    by_plu = {}
    for item in items:
        previous = by_plu.setdefault(item["plu"], item)
        if previous != item:
            raise ValueError(f"PLU {item['plu']} appears twice with different values")

    by_sku = defaultdict(list)
    for item in by_plu.values():
        by_sku[item["sku"]].append(item)

    # Owner corrections, kept outside the export so re-running does not lose them.
    names, merged = {}, defaultdict(list)
    overrides = out.parent / "overrides.csv"
    if overrides.exists():
        with open(overrides, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["sku"] not in by_sku or (row["merge_into"] and row["merge_into"] not in by_sku):
                    raise ValueError(f"override refers to an unknown SKU: {row}")
                if row["name"]:
                    names[row["sku"]] = row["name"]
                if row["merge_into"]:
                    by_sku[row["merge_into"]] += by_sku.pop(row["sku"])
                    merged[row["merge_into"]].append(row["sku"])

    def display_name(sku):
        own = [i for i in by_sku[sku] if i["sku"] == sku]
        return names.get(sku) or max(own, key=lambda i: i["plu"])["name"]

    def value_of(sku):
        return -sum((i["qoh"] * i["mrp"] for i in by_sku[sku] if i["qoh"] < 0), Decimal(0))

    current = {sku: display_name(sku) for sku in by_sku}
    safe, doubtful = find_duplicates(by_sku, current)

    # Join a SKU to a group only if its name matches every member, so that
    # "X 1" cannot bridge "X 1L" and "X 1KG".
    group_of = {sku: [sku] for sku in by_sku}
    for a, b in sorted(safe):
        left, right = group_of[a], group_of[b]
        if left is not right and all(same_name(current[x], current[y]) for x in left for y in right):
            left += right
            for sku in right:
                group_of[sku] = left

    merge_log = []
    for members in {id(g): g for g in group_of.values()}.values():
        if len(members) < 2:
            continue
        # Keep the owner-named SKU if there is one, otherwise the busiest.
        keep = max(members, key=lambda s: (s in names, value_of(s), len(by_sku[s]), s))
        for sku in sorted(set(members) - {keep}):
            why = safe.get((min(keep, sku), max(keep, sku)), "matched through another duplicate")
            merge_log.append({"kept_sku": keep, "kept_name": current[keep], "merged_sku": sku,
                              "merged_name": current[sku], "reason": why})
            by_sku[keep] += by_sku.pop(sku)
            merged[keep] += [sku, *merged.pop(sku, [])]

    owner = {old: new for new, olds in merged.items() for old in olds}
    review = []
    for (a, b), why in doubtful.items():
        x, y = owner.get(a, a), owner.get(b, b)
        if x != y:
            review.append({"sku_a": x, "name_a": current[x], "sku_b": y, "name_b": current[y], "reason": why,
                           "value_proxy": (value_of(x) + value_of(y)).quantize(Decimal("0.01"))})
    review = list({(r["sku_a"], r["sku_b"]): r for r in review}.values())
    review.sort(key=lambda r: -r["value_proxy"])

    name_count = Counter(display_name(sku) for sku in by_sku)
    variants, products = [], []
    for sku, group in sorted(by_sku.items()):
        group.sort(key=lambda i: (i["sku"] == sku, i["plu"]))  # merged-in SKUs never set "latest"
        name = display_name(sku)
        latest = group[-1]  # highest PLU suffix is assumed to be the newest batch
        quantity, unit = pack(name)
        cat = category(name)
        negative = -sum((i["qoh"] for i in group if i["qoh"] < 0), Decimal(0))
        flags = [flag for flag, on in (
            ("duplicate_name", name_count[name] > 1),
            ("several_names", len({i["name"] for i in group}) > 1),
            ("uncategorised", cat == "Uncategorised"),
            ("no_pack_size", not quantity),
            ("negative_stock", negative > 0),
        ) if on]
        value = -sum((i["qoh"] * i["mrp"] for i in group if i["qoh"] < 0), Decimal(0))
        products.append({
            "sku": sku,
            "name": name,
            "merged_skus": "|".join(merged[sku]),
            "brand_inferred": brand(name),
            "category_inferred": cat,
            "pack_quantity": quantity,
            "pack_unit": unit,
            "latest_mrp": latest["mrp"],
            "min_mrp": min(i["mrp"] for i in group),
            "max_mrp": max(i["mrp"] for i in group),
            "batches": len(group),
            "stock_on_record": sum(i["qoh"] for i in group),
            "negative_stock_units": negative,
            "negative_stock_value_at_mrp": value.quantize(Decimal("0.01")),
            "flags": "|".join(flags),
        })
        variants += [{"sku": i["sku"], "product_sku": sku, "plu": i["plu"], "name": i["name"], "mrp": i["mrp"],
                      "stock_on_record": i["qoh"]} for i in group]

    write(out / "products.csv", products)
    write(out / "variants.csv", variants)

    # Negative stock is the only sign of a sale in this export.
    # Items with no readable name and non-grocery lines are left out.
    sold = sorted((p for p in products
                   if p["negative_stock_units"] > 0
                   and p["category_inferred"] != "Non-grocery / service"
                   and re.search(r"[A-Z]{2}", p["name"])),
                  key=lambda p: -p["negative_stock_value_at_mrp"])
    write(out / "sold_products.csv", [{
        "rank": rank,
        "product": p["name"].strip(" .-"),
        "category": p["category_inferred"],
        "brand": p["brand_inferred"],
        "mrp": p["latest_mrp"],
        "estimated_quantity_sold": p["negative_stock_units"],
        "sku": p["sku"],
    } for rank, p in enumerate(sold, 1)])
    unnamed = [p["name"] for p in products
               if p["negative_stock_units"] > 0 and not re.search(r"[A-Z]{2}", p["name"])]
    print(f"sold list {len(sold)}, unreadable names left out {len(unnamed)}: {unnamed[:10]}")
    write(out / "merged_duplicates.csv", merge_log)
    write(out / "duplicates_to_review.csv", review)
    print(f"merged {len(merge_log)} duplicate SKUs, {len(review)} pairs left to review")

    print(f"lines read {len(items)}, batches {len(variants)}, products {len(products)}")
    print(f"stock total {sum(i['qoh'] for i in items)}")
    print(f"stock x MRP total {sum(i['qoh'] * i['mrp'] for i in items):.2f}")
    stats = defaultdict(lambda: [0, Decimal(0)])
    for p in products:
        stats[p["category_inferred"]][0] += 1
        stats[p["category_inferred"]][1] += p["negative_stock_value_at_mrp"]
    print("\ncategory: products, value proxy")
    for name, (count, units) in sorted(stats.items(), key=lambda s: -s[1][1]):
        print(f"  {name}: {count}, {units:.0f}")
    flags = Counter(f for p in products for f in p["flags"].split("|") if f)
    print("\nflags", dict(flags))
    print("brand found", sum(bool(p["brand_inferred"]) for p in products))
    top = sorted(products, key=lambda p: -p["negative_stock_value_at_mrp"])
    print("\ntop 40")
    for p in top[:40]:
        print(f"  {p['name']} | {p['category_inferred']} | {p['brand_inferred']} | mrp {p['latest_mrp']} | {p['negative_stock_units']} | {p['negative_stock_value_at_mrp']}")
    total = sum(p["negative_stock_value_at_mrp"] for p in products)
    for n in (50, 200, 1000):
        print(f"top {n} share {sum(p['negative_stock_value_at_mrp'] for p in top[:n]) / total:.0%}")
    print("moved at all", sum(p["negative_stock_units"] > 0 for p in products))
    print("\nuncategorised sample", [p["name"] for p in top if p["category_inferred"] == "Uncategorised"][:40])
    import random
    random.seed(1)
    print("\nrandom top-1000 check", [(p["name"], p["category_inferred"]) for p in random.sample(top[:1000], 60)])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
