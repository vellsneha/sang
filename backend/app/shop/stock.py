"""Which items customers are shown. SHOP_ITEMS_LIMIT keeps a public demo to the store's top items."""

import os

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.db.models_core import Product


def limit() -> int:
    """How many items the shop offers. 0 means all of them."""
    value = os.environ.get("SHOP_ITEMS_LIMIT", "").strip()
    return int(value) if value.isdigit() else 0


def top(store_id: int, count: int):
    """The ids of the best sellers, those with a photo first."""
    p = aliased(Product)
    return (select(p.id).where(p.store_id == store_id, p.is_active, p.mrp > 0)
            .order_by((func.coalesce(p.image_file, "") == "").asc(), p.sales_rank.asc().nulls_last(), p.name)
            .limit(count))


def on_sale(store_id: int) -> tuple:
    """The conditions for a product a customer may see and order."""
    mine = (Product.store_id == store_id, Product.is_active)
    return (*mine, Product.id.in_(top(store_id, limit()))) if limit() else mine


def sold(db, store_id: int, product_id: int):
    """The product, if a customer may order it."""
    return db.scalar(select(Product).where(Product.id == product_id, *on_sale(store_id)))


def notice() -> str:
    return f"This is a demo: only {limit()} items are available." if limit() else ""
