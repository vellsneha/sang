"""The public demo of the poster chat.

Each visitor gets a store of their own holding a copy of the top items, so nothing they approve can reach the
real store's prices or offers. New backgrounds cost money, so a day's worth is limited."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models_core import Product, Store, User
from app.db.models_marketing import Background, OutboundRequest
from app.shop import stock

STORE = "Sang Kirana Store"
ITEMS = 20
PER_VISITOR, PER_DAY = 3, 20  # new backgrounds in 24 hours
DOMAIN = "@demo.invalid"
COPIED = ("sku", "name", "brand", "pack_size", "sold_by", "mrp", "sales_rank", "image_file")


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
    top = db.scalars(select(Product).where(Product.id.in_(stock.top(real_store, ITEMS))))
    db.add_all(Product(store_id=store.id, **{field: getattr(product, field) for field in COPIED}) for product in top)
    for frame in db.scalars(select(Background).where(Background.store_id == real_store)):
        db.add(Background(store_id=store.id, style=frame.style, format=frame.format, file_name=frame.file_name,
                          approved=frame.approved, created_by=user.id))
    db.commit()
    return user


def welcome(db: Session, store_id: int) -> str:
    items = db.scalars(select(Product).where(Product.store_id == store_id)
                       .order_by(Product.sales_rank.asc().nulls_last(), Product.name))
    lines = "\n".join(f"• {p.name} {p.pack_size}".rstrip() + f" (MRP ₹{p.mrp:,.0f})" for p in items)
    return (f"Welcome to the Sang poster demo.\n\nPlease note: only these {ITEMS} items are available in the demo.\n"
            f"{lines}\n\nSend an item and your price, such as: sugar 1kg 50\n"
            "Reply to a poster to change it. Send items to see this list again.")


NOTICE = f"This is a demo: only {ITEMS} items are available. Send items to see them."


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
