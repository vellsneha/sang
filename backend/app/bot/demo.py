"""The public demo.

Each visitor gets a store of their own holding a copy of the top items. They shop in it, make posters for it and
run it as its owner, so nothing they do reaches the real store. New backgrounds cost money, so a day's worth is
limited."""

import os
from datetime import date, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models_core import Category, Product, Store, User
from app.db.models_marketing import Background, Offer, OutboundRequest
from app.shop import stock

STORE = "Sang Kirana Store"
ITEMS = 20
PER_VISITOR, PER_DAY = 3, 20  # new backgrounds in 24 hours
DOMAIN = "@demo.invalid"
COPIED = ("sku", "name", "brand", "pack_size", "sold_by", "mrp", "current_selling_price", "sales_rank", "image_file")
OFFERED = ("product_name", "brand", "pack_size", "sold_by", "selling_price", "mrp", "image_file", "valid_from",
           "valid_until")


def is_open() -> bool:
    """Visitors get a store of their own only while the poster demo is public."""
    return os.environ.get("TELEGRAM_OPEN_POSTER", "").strip().lower() == "true"


def account(db: Session, store_id: int) -> User | None:
    """The visitor who owns this store, or None for a real store."""
    return db.scalar(select(User).where(User.store_id == store_id, User.email.endswith(DOMAIN)))


def chat_of(user: User) -> int:
    """The visitor's Telegram chat."""
    return int(user.email.removesuffix(DOMAIN).removeprefix("tg-"))


def visitor(db: Session, person: str, real_store: int) -> User:
    """This visitor's own account and store, made on their first message. Nobody can sign in with it."""
    email = f"{person}{DOMAIN}"
    if user := db.scalar(select(User).where(User.email == email)):
        return user
    store = Store(name=STORE)
    db.add(store)
    db.flush()
    user = User(store_id=store.id, name="Demo visitor", email=email, password_hash="!", role="owner",
                is_active=False)
    db.add(user)
    db.flush()
    shown = or_(Product.id.in_(stock.top(real_store, ITEMS)), Product.id.in_(stock.special(real_store)))
    top = db.scalars(select(Product).where(shown, Product.is_active))
    categories: dict[int, Category] = {}
    copies = []
    for product in top:
        copy = Product(store_id=store.id, **{field: getattr(product, field) for field in COPIED})
        if source := product.category:
            if source.id not in categories:
                categories[source.id] = Category(store_id=store.id, name=source.name,
                                                 pricing_group=source.pricing_group)
            copy.category = categories[source.id]
        db.add(copy)
        copies.append((product.id, copy))
    db.flush()
    for original, copy in copies:  # offers running now show in the visitor's shop too
        for offer in db.scalars(select(Offer).where(Offer.store_id == real_store, Offer.product_ref == original,
                                                    Offer.revoked_at.is_(None), Offer.valid_until >= date.today())):
            db.add(Offer(store_id=store.id, store_name=STORE, product_ref=copy.id, approved_by=user.id,
                         **{field: getattr(offer, field) for field in OFFERED}))
    for frame in db.scalars(select(Background).where(Background.store_id == real_store)):
        db.add(Background(store_id=store.id, style=frame.style, format=frame.format, file_name=frame.file_name,
                          approved=frame.approved, created_by=user.id))
    db.commit()
    return user


def welcome(db: Session, store_id: int) -> str:
    items = db.scalars(select(Product).where(Product.store_id == store_id, Product.id.not_in(stock.special(store_id)))
                       .order_by(Product.sales_rank.asc().nulls_last(), Product.name))
    lines = "\n".join(f"• {p.name} {p.pack_size}".rstrip() + f" (MRP ₹{p.mrp:,.0f})" for p in items)
    return (f"Welcome to the Sang poster demo.\n\nPlease note: the demo has these {ITEMS} items and Kerala items.\n"
            f"{lines}\n\nSend an item and your price, such as: sugar 1kg 50\n"
            "Reply to a poster to change it. Send items to see this list again.\n\n"
            "You are also the owner of your own demo shop. Order something in our shop bot, then tap Manage store "
            "below to see the order and change products and offers.")


NOTICE = f"This is a demo: only the top {ITEMS} items and Kerala items are available. Send items to see them."


def may_draw(db: Session, store_id: int) -> str:
    """Why a new background cannot be made now, or nothing if it can."""
    since = db.scalar(select(func.now())).replace(tzinfo=None) - timedelta(days=1)
    recent = select(func.count()).select_from(OutboundRequest).where(OutboundRequest.sent_at >= since)
    if db.scalar(recent.where(OutboundRequest.store_id == store_id)) >= PER_VISITOR:
        return f"the demo allows {PER_VISITOR} new backgrounds a day"
    demo_users = list(db.scalars(select(User.id).where(User.email.endswith(DOMAIN))))
    if db.scalar(recent.where(OutboundRequest.sent_by.in_(demo_users))) >= PER_DAY:
        return "the demo's new backgrounds are used up for today"
    return ""
