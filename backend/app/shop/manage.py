"""The owner's side of the shop page: orders, product details, photos and offers, from the phone.

It is opened from the poster bot and served beside the shop page, under /o/.
This can change prices, so it is for the owner alone: Telegram signs who opened it;
a WhatsApp link must be opened within ten minutes, and the first browser keeps it."""

import base64
import hmac
import json
import logging
import os
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from app.bot import demo
from app.catalog import routes as catalog
from app.core.config import telegram_owners
from app.db.core import Session
from app.db.models_core import Category, Order, Product, Store, User
from app.db.models_marketing import Offer
from app.publishing import routes as publishing
from app.shop import routes as orders_api
from app.shop import web

router = APIRouter(prefix="/o")
log = logging.getLogger("uvicorn.error")
LASTS = 12 * 60 * 60  # how long a link works
OPEN_WITHIN = 10 * 60  # how long a WhatsApp link may wait to be opened
PAGE = 30
COMMANDS = {"manage", "manage store", "orders", "products", "my products", "edit products", "update products"}
_poster_bot: list[str] = []


def token(store_id: int, person: str, now: float | None = None) -> str:
    body = base64.urlsafe_b64encode(json.dumps([store_id, person, int(now or time.time())]).encode()).decode()
    return f"{body}.{web._sign('owner|' + body)}"  # a customer's token never passes here


def link(store_id: int, person: str) -> str:
    base = web.public_url()
    return f"{base}/o/{token(store_id, person)}" if base else ""


def reply(store_id: int, person: str) -> dict:
    """The chat message that opens the page. The caller has checked that this is the owner."""
    url = link(store_id, person)
    if not url:
        return {"type": "text", "text": "The page address is not ready. Please try again in a minute."}
    return {"type": "link", "text": "Handle orders, and update products and offers.",
            "button": "Manage store", "url": url}


def chat_link() -> str:
    """Opens the poster chat, which answers with a fresh Manage store button. "" when its name is unknown."""
    if not _poster_bot:
        try:
            from app.bot import telegram

            _poster_bot.append(telegram._call("getMe", {}, bot="poster")["username"])
        except Exception as error:
            log.warning("No bot name: %s", type(error).__name__)
            return ""
    return f"https://t.me/{_poster_bot[0]}?start=manage"


def _read(value: str, old_is_fine: bool = False) -> tuple[int, str, int]:
    body, _, signature = value.partition(".")
    if not hmac.compare_digest(signature.encode(), web._sign("owner|" + body).encode()):
        raise HTTPException(404)
    store_id, person, issued = json.loads(base64.urlsafe_b64decode(body))
    if issued + LASTS < time.time() and not old_is_fine:
        raise HTTPException(410, "This link has expired. Tap below for a new one.",
                            headers={"x-chat": chat_link() if person.startswith("tg-") else ""})
    return store_id, person, issued


def _known(request: Request, store_id: int, person: str) -> bool:
    if person.startswith("tg-"):
        owner = person.removeprefix("tg-") in telegram_owners()
        return (owner or bool(_visitor(store_id, person))) and web._telegram_says(
            request.headers.get("x-telegram-data", ""), person, "TELEGRAM_BOT_TOKEN")
    expires, _, signature = request.cookies.get(web._cookie(store_id, "owner|" + person), "").partition(".")
    wanted = web._sign(f"owner-device|{store_id}|{person}|{expires}")
    return expires.isdigit() and int(expires) > time.time() and hmac.compare_digest(signature.encode(), wanted.encode())


def _visitor(store_id: int, person: str) -> int:
    """The demo account of this person, if this store is their own. 0 otherwise."""
    if not demo.is_open():
        return 0
    with Session() as db:
        user = demo.account(db, store_id)
        return user.id if user and user.email == f"{person}{demo.DOMAIN}" else 0


REFUSED = "This page is only for the store owner. Open it from the button in your own chat with the poster maker."


def owner(value: str, request: Request, response: Response) -> dict:
    """Every request below depends on this."""
    store_id, person, _ = _read(value)
    if not _known(request, store_id, person):
        raise HTTPException(401, REFUSED)
    response.headers.update(web.HEADERS)
    if visiting := _visitor(store_id, person):
        return {"user_id": visiting, "store_id": store_id, "role": "owner", "demo": True}
    email = os.environ.get("WHATSAPP_OWNER_EMAIL" if person.startswith("wa-") else "TELEGRAM_OWNER_EMAIL", "").strip()
    with Session() as db:
        user = db.scalar(select(User).where(User.email == (email or "owner@store.local"), User.role == "owner",
                                            User.store_id == store_id, User.is_active))
        if not user:
            raise HTTPException(401, REFUSED)
        return {"user_id": user.id, "store_id": store_id, "role": "owner"}


@router.get("/{value}", response_class=HTMLResponse)
def page(value: str):
    _read(value, old_is_fine=True)  # an old link still loads, to offer a new one
    return HTMLResponse((Path(__file__).parent / "manage.html").read_text(), headers=web.HEADERS)


@router.post("/{value}/open", status_code=204)
def open_link(value: str, request: Request, response: Response):
    store_id, person, issued = _read(value)
    if _known(request, store_id, person):
        web._claim("owner|" + value)
        return
    late = issued + OPEN_WITHIN < time.time()
    if person.startswith("tg-") or late or not web._claim("owner|" + value):
        raise HTTPException(401, REFUSED)
    expires = int(time.time()) + LASTS
    response.set_cookie(web._cookie(store_id, "owner|" + person),
                        f"{expires}.{web._sign(f'owner-device|{store_id}|{person}|{expires}')}",
                        max_age=LASTS, path="/o/", secure=True, httponly=True, samesite="strict")


@router.get("/{value}/start")
def start(who: dict = Depends(owner)):
    with Session() as db:
        rows = db.scalars(select(Category).where(Category.store_id == who["store_id"]).order_by(Category.name))
        return {"store": db.get(Store, who["store_id"]).name, "demo": who.get("demo", False),
                "categories": [{"id": c.id, "name": c.name} for c in rows]}


def _live(store_id: int):
    return (select(Offer).where(Offer.store_id == store_id, Offer.revoked_at.is_(None),
                                Offer.valid_until >= date.today()).order_by(Offer.id.desc()))


def _item(db, p: Product) -> dict:
    offer = db.scalar(_live(p.store_id).where(Offer.product_ref == p.id).limit(1))
    price = web.shop.price_of(db, p)
    return {"id": p.id, "name": p.name, "brand": p.brand, "pack_size": p.pack_size, "sold_by": p.sold_by,
            "category_id": p.category_id, "mrp": str(p.mrp), "is_active": p.is_active,
            # A new photo gives a new value, so the phone never shows its old copy.
            "image": (p.image_file or "").split(".")[0],
            "price": None if price is None else str(price),
            "offer": offer and {"price": str(offer.selling_price), "until": offer.valid_until.isoformat()}}


@router.get("/{value}/products")
def products(q: str = "", category: int = 0, view: str = "", start: int = 0, who: dict = Depends(owner)):
    wanted = [Product.store_id == who["store_id"], Product.deleted_at.is_(None),
              Product.is_active != (view == "hidden")]
    if category:
        wanted.append(Product.category_id == category)
    for word in q.lower().split()[:6]:
        wanted.append(func.lower(Product.name).contains(web.shop.SPELLING.get(word, word), autoescape=True))
    with Session() as db:
        if view == "offers":
            wanted.append(Product.id.in_(_live(who["store_id"]).with_only_columns(Offer.product_ref).order_by(None)))
        found = db.scalars(select(Product).where(*wanted)
                           .order_by(Product.sales_rank.asc().nulls_last(), Product.name, Product.id)
                           .offset(max(start, 0)).limit(PAGE + 1)).all()
        return {"items": [_item(db, p) for p in found[:PAGE]], "more": len(found) > PAGE}


@router.get("/{value}/image/{product_id}")
def image(product_id: int, who: dict = Depends(owner)):
    with Session() as db:
        return web.thumbnail(catalog.get_product(db, who, product_id))


class Details(catalog.ProductBody):
    is_active: bool


@router.put("/{value}/products/{product_id}")
def save(product_id: int, body: Details, who: dict = Depends(owner)):
    with Session() as db:
        if catalog.get_product(db, who, product_id).deleted_at:
            raise HTTPException(404, "This product was deleted.")
        offer = db.scalar(_live(who["store_id"]).where(Offer.product_ref == product_id).limit(1))
        if offer and offer.selling_price > body.mrp:
            raise HTTPException(422, "The offer price is above this MRP. End the offer first.")
        catalog.edit_product(product_id, catalog.ProductBody(**body.model_dump(exclude={"is_active"})), who, db)
        product = db.get(Product, product_id)
        product.is_active = body.is_active
        if product.current_selling_price is not None and product.current_selling_price > product.mrp:
            product.current_selling_price = None  # never sell above the printed price
        db.commit()
        return _item(db, product)


@router.delete("/{value}/products/{product_id}", status_code=204)
def delete(product_id: int, who: dict = Depends(owner)):
    """Gone from the shop, posters and lists. Past orders keep it, so the row itself stays."""
    if who.get("demo"):
        raise HTTPException(403, "Deleting products is off in the demo.")
    with Session() as db:
        product = catalog.get_product(db, who, product_id)
        for offer in db.scalars(_live(who["store_id"]).where(Offer.product_ref == product_id)).all():
            publishing.revoke(offer.id, who, db)
        product.is_active, product.deleted_at = False, product.deleted_at or datetime.now()
        catalog.audit(db, who, "product.delete", "product", product.id)
        db.commit()


class NewOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    until: date
    checked: bool  # the owner has checked the MRP on the shelf and that it is in stock


@router.post("/{value}/products/{product_id}/offer")
def start_offer(product_id: int, body: NewOffer, who: dict = Depends(owner)):
    if body.until > date.today() + timedelta(days=90):
        raise HTTPException(422, "Choose a date within 90 days.")
    with Session() as db:
        publishing.approve(publishing.Approval(
            product_id=product_id, selling_price=body.price, valid_from=date.today(), valid_until=body.until,
            mrp_checked=body.checked, in_stock=body.checked), who, db)
        return _item(db, db.get(Product, product_id))


@router.delete("/{value}/products/{product_id}/offer")
def end_offer(product_id: int, who: dict = Depends(owner)):
    with Session() as db:
        catalog.get_product(db, who, product_id)
        for offer in db.scalars(_live(who["store_id"]).where(Offer.product_ref == product_id)).all():
            publishing.revoke(offer.id, who, db)
        return _item(db, db.get(Product, product_id))


@router.post("/{value}/products/{product_id}/photo")
async def photo(product_id: int, file: UploadFile, remove_background: bool = False, who: dict = Depends(owner)):
    if who.get("demo"):  # no strangers' files on the server
        raise HTTPException(403, "Changing photos is off in the demo.")
    with Session() as db:
        await catalog.upload_image(product_id, file, remove_background, who, db)
        return _item(db, db.get(Product, product_id))


WAITING = ("new", "accepted", "ready")


@router.get("/{value}/orders")
def orders(who: dict = Depends(owner)):
    """Everything still to be handed over, oldest first, then the latest finished ones."""
    mine = select(Order).where(Order.store_id == who["store_id"])
    with Session() as db:
        waiting = db.scalars(mine.where(Order.status.in_(WAITING)).order_by(Order.id).limit(100)).all()
        done = db.scalars(mine.where(Order.status.not_in(WAITING)).order_by(Order.id.desc()).limit(20)).all()
        # The database keeps local time without a zone; the phone needs the actual moment.
        moment = func.extract("epoch", func.timezone(func.current_setting("TimeZone"), Order.created_at))
        shown = [o.id for o in (*waiting, *done)]
        placed = dict(db.execute(select(Order.id, moment).where(Order.id.in_(shown))).all())

        def card(o):
            return {**orders_api._json(o), "placed": int(placed[o.id])}

        return {"waiting": [card(o) for o in waiting], "done": [card(o) for o in done]}


@router.post("/{value}/orders/{order_id}/lines/{line_id}")
def set_missing(order_id: int, line_id: int, body: orders_api.Missing, who: dict = Depends(owner)):
    with Session() as db:
        return orders_api.set_missing(order_id, line_id, body, who, db)


@router.post("/{value}/orders/{order_id}/status")
def set_status(order_id: int, body: orders_api.Status, who: dict = Depends(owner)):
    with Session() as db:
        return orders_api.set_status(order_id, body, who, db)
