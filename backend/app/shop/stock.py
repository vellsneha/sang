"""Which items customers are shown. SHOP_ITEMS_LIMIT keeps a public demo to the store's top items."""

import os

from sqlalchemy import func, or_, select
from sqlalchemy.orm import aliased

from app.db.models_core import Category, Product

SPECIAL = "Kerala items"  # this category is on sale in full, on top of the limit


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


def special(store_id: int):
    """The ids of the products in the speciality category."""
    return (select(Product.id).join(Category, Product.category_id == Category.id)
            .where(Product.store_id == store_id, Category.name == SPECIAL, Product.mrp > 0))


def on_sale(store_id: int) -> tuple:
    """The conditions for a product a customer may see and order."""
    mine = (Product.store_id == store_id, Product.is_active)
    if not limit():
        return mine
    return (*mine, or_(Product.id.in_(top(store_id, limit())), Product.id.in_(special(store_id))))


def sold(db, store_id: int, product_id: int):
    """The product, if a customer may order it."""
    return db.scalar(select(Product).where(Product.id == product_id, *on_sale(store_id)))


def notice() -> str:
    return f"This is a demo: only the top {limit()} items and {SPECIAL} are available." if limit() else ""
