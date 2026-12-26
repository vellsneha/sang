"""Read a catalogue file (CSV or XLSX) and upsert products by SKU."""

import csv
import io
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models_core import Category, Product

# our field -> accepted column headers
FIELDS = {
    "sku": ["product_id", "sku"],
    "name": ["product_name", "name"],
    "brand": ["brand"],
    "category": ["category"],
    "pack_size": ["pack_size"],
    "sold_by": ["sold_by"],
    "mrp": ["mrp"],
    "our_price": ["our_price", "selling_price"],
    "estimated_qty_sold": ["estimated_qty_sold"],
    "sales_rank": ["sales_rank"],
    "pricing_group": ["pricing_group"],
    "needs_check": ["needs_check"],
}
REQUIRED = ("sku", "name", "mrp")


def read_table(filename: str, data: bytes) -> tuple[list[str], list[list[str]]]:
    if filename.lower().endswith(".xlsx"):
        sheet = load_workbook(io.BytesIO(data), read_only=True, data_only=True).active
        rows = [["" if v is None else str(v) for v in r] for r in sheet.iter_rows(values_only=True)]
    elif filename.lower().endswith(".csv"):
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    else:
        raise ValueError("Upload a .csv or .xlsx file")
    if not rows:
        raise ValueError("The file is empty")
    return [h.strip() for h in rows[0]], rows[1:]


def suggest_mapping(headers: list[str]) -> dict[str, str]:
    lower = {h.lower(): h for h in headers}
    return {field: lower[alias] for field, aliases in FIELDS.items()
            for alias in reversed(aliases) if alias in lower}


def _decimal(text: str, field: str, places: str = "0.01") -> Decimal | None:
    text = text.strip().replace(",", "")
    if not text:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{field} is not a number: {text!r}") from None
    if not value.is_finite() or value < 0 or value >= Decimal("1e9"):
        raise ValueError(f"{field} is out of range: {text!r}")
    return value.quantize(Decimal(places), ROUND_HALF_UP)


def parse(headers, rows, mapping) -> tuple[list[dict], list[dict]]:
    missing = [f for f in REQUIRED if mapping.get(f) not in headers]
    if missing:
        raise ValueError(f"Choose a column for: {', '.join(missing)}")
    index = {f: headers.index(c) for f, c in mapping.items() if f in FIELDS and c in headers}
    good, bad, seen = [], [], set()
    for number, row in enumerate(rows, 2):
        cell = {f: row[i].strip() if i < len(row) else "" for f, i in index.items()}
        try:
            if not cell["sku"] or not cell["name"]:
                raise ValueError("SKU and name are required")
            if cell["sku"] in seen:
                raise ValueError(f"SKU {cell['sku']} appears twice in this file")
            mrp = _decimal(cell["mrp"], "MRP")
            if not mrp:
                raise ValueError("MRP must be above zero")
            price = _decimal(cell.get("our_price", ""), "Our price")
            if price is not None and not 0 < price <= mrp:
                raise ValueError("Our price must be above zero and not above MRP")
            rank = _decimal(cell.get("sales_rank", ""), "Sales rank", "1")
            item = {
                "sku": cell["sku"], "name": cell["name"], "mrp": mrp, "suggested_price": price,
                "brand": cell.get("brand", ""), "category": cell.get("category", ""),
                "pricing_group": cell.get("pricing_group")
                if cell.get("pricing_group") in ("A", "B", "C") else None,
                "pack_size": cell.get("pack_size", ""),
                "sold_by": "weight" if cell.get("sold_by") == "weight" else "piece",
                "estimated_qty_sold": _decimal(cell.get("estimated_qty_sold", ""), "Quantity", "0.001"),
                "sales_rank": None if rank is None else int(rank),
                "needs_check": cell.get("needs_check", ""),
            }
            seen.add(cell["sku"])
            good.append(item)
        except ValueError as error:
            bad.append({"row": number, "error": str(error)})
    return good, bad


def apply(db: Session, store_id: int, items: list[dict]) -> dict:
    """Idempotent: the same file twice changes nothing. Owner edits are kept."""
    categories = {c.name: c for c in db.scalars(select(Category).where(Category.store_id == store_id))}
    for item in items:
        if item["category"] and item["category"] not in categories:
            categories[item["category"]] = Category(store_id=store_id, name=item["category"],
                                                    pricing_group=item["pricing_group"])
            db.add(categories[item["category"]])
    db.flush()

    existing = {p.sku: p for p in db.scalars(select(Product).where(Product.store_id == store_id))}
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    for item in items:
        category = categories.get(item["category"])
        values = {k: v for k, v in item.items() if k not in ("sku", "category", "pricing_group")}
        values["category_id"] = category.id if category else None
        product = existing.get(item["sku"])
        if product is None:
            db.add(Product(store_id=store_id, sku=item["sku"], **values))
            counts["created"] += 1
            continue
        if product.owner_edited:
            values = {k: values[k] for k in ("estimated_qty_sold", "sales_rank", "suggested_price")}
        if values.get("suggested_price") is None:
            values.pop("suggested_price", None)
        changes = {k: v for k, v in values.items() if getattr(product, k) != v}
        for key, value in changes.items():
            setattr(product, key, value)
        counts["updated" if changes else "unchanged"] += 1
    return counts
