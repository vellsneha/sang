"""Build the marketing catalogue from the POS stock export.

Usage: python3 scripts/build_catalogue.py stockstatus.chr data

Writes data/catalogue.csv and applies data/overrides.csv if present. The
intermediate files from clean_stock.py are discarded.
"""

import contextlib
import csv
import io
import re
import sys
import tempfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

import clean_stock
from clean_names import clean_name, split_pack

# Suggested only; the owner can change any product's group.
TRAFFIC = {"Rice and grains", "Atta and flour", "Pulses and lentils", "Cooking oils", "Sugar and salt", "Dairy"}
MARGIN = {"Cosmetics", "Dry fruits and nuts", "Baby care"}


def read(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def pack_size(quantity, unit):
    if not quantity:
        return ""
    value = Decimal(quantity)
    if unit in ("g", "ml") and value >= 1000:
        value, unit = value / 1000, {"g": "kg", "ml": "L"}[unit]
    return f"{value.normalize():f} {unit}"


def unit_price(mrp, quantity, unit):
    if not quantity or unit not in ("g", "ml"):
        return ""
    return (Decimal(mrp) * 1000 / Decimal(quantity)).quantize(Decimal("0.01"))


def pricing_group(category):
    if category == "Uncategorised":
        return ""
    return "A" if category in TRAFFIC else "C" if category in MARGIN else "B"


def build(folder, target):
    by_weight = {v["product_sku"] for v in read(folder / "variants.csv")
                 if Decimal(v["stock_on_record"]) % 1}
    duplicates = {r[k] for r in read(folder / "duplicates_to_review.csv") for k in ("sku_a", "sku_b")}
    products = [p for p in read(folder / "products.csv")
                if p["category_inferred"] != "Non-grocery / service" and re.search(r"[A-Z]{2}", p["name"])]
    products.sort(key=lambda p: (-Decimal(p["negative_stock_value_at_mrp"]), p["name"]))

    names = {p["sku"]: clean_name(p["name"], p["latest_mrp"]) for p in products}
    split = {sku: split_pack(name) for sku, name in names.items()}
    repeated = {key for key, count in Counter(split.values()).items() if count > 1}

    rows = []
    for position, p in enumerate(products, 1):
        sold = Decimal(p["negative_stock_units"]) > 0
        rank = position if sold else ""
        category = p["category_inferred"]
        full_name = names[p["sku"]]
        name, size = split[p["sku"]]
        quantity, unit = clean_stock.pack(size)
        checks = [reason for reason, applies in (
            ("set category", category == "Uncategorised"),
            ("name too general", " " not in full_name),
            ("possible duplicate", p["sku"] in duplicates or (name, size) in repeated),
        ) if applies]
        rows.append({
            "product_id": p["sku"],
            "product_name": name,
            "brand": p["brand_inferred"],
            "category": category,
            "pack_size": pack_size(quantity, unit),
            "sold_by": "weight" if p["sku"] in by_weight else "piece",
            "mrp": p["latest_mrp"],
            "mrp_per_kg_or_litre": unit_price(p["latest_mrp"], quantity, unit),
            "our_price": "",
            "estimated_qty_sold": p["negative_stock_units"] if sold else "",
            "sales_rank": rank,
            "popularity": "" if not sold else "Top 200" if rank <= 200 else "Top 1000" if rank <= 1000 else "Other",
            "pricing_group": pricing_group(category),
            "needs_check": "; ".join(checks),
        })

    with open(target, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"products {len(rows)}")
    for column in rows[0]:
        print(f"  {column}: filled {sum(r[column] != '' for r in rows)}")
    top = [r for r in rows if r["popularity"] == "Top 200"]
    print("top 200: sold by", Counter(r["sold_by"] for r in top),
          "needs check", sum(bool(r["needs_check"]) for r in top),
          "no pack size", sum(not r["pack_size"] for r in top))


def main(source, data_dir):
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    # Inside data_dir so that clean_stock finds overrides.csv one level up.
    with tempfile.TemporaryDirectory(dir=data_dir) as work:
        with contextlib.redirect_stdout(io.StringIO()):
            clean_stock.main(source, work)
        build(Path(work), data_dir / "catalogue.csv")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
