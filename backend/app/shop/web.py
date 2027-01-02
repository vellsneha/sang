"""The shop as a web page, opened from the chat: browse, fill a cart, send one order.

    python -m app.shop.web

It is the only thing a tunnel points at. Every address carries a signed, expiring
token saying which customer it belongs to; without one there is nothing to see.
A link can be forwarded, so it belongs to one phone: Telegram signs who opened it;
on WhatsApp the first browser to open it keeps it. Anyone else is sent to start
their own chat."""

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import ssl
import time
import urllib.error
import urllib.request
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl

import certifi
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on

from app.core import config
from app.db.core import Session
from app.db.models_core import Category, Order, Product, Store
from app.db.models_marketing import Offer
from app.marketing.render import money
from app.shop import changes, feedback, stock
from app.shop import service as shop

log = logging.getLogger("uvicorn.error")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PORT = 8103
LASTS = 24 * 60 * 60  # how long a link works
PAGE = 40
_orders: dict[str, list[float]] = defaultdict(list)
_working: dict[str, float] = {}  # addresses seen to answer, and when
_chat_number: list[str] = []
KNOWN_FOR = 180 * 24 * 60 * 60  # how long a phone stays confirmed
_bot_name: list[str] = []
HEADERS = {"referrer-policy": "no-referrer", "x-content-type-options": "nosniff", "x-robots-tag": "noindex",
           "cache-control": "no-store"}


def _secret() -> bytes:
    path = config.VAR_DIR / "shop-secret"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600), "w") as handle:
            handle.write(secrets.token_hex(32))
    return path.read_bytes()


def _sign(body: str) -> str:
    return hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()[:32]


def token(store_id: int, customer: str, now: float | None = None) -> str:
    body = base64.urlsafe_b64encode(json.dumps([store_id, customer, int(now or time.time()) + LASTS]).encode()).decode()
    return f"{body}.{_sign(body)}"


def _who(value: str, old_is_fine: bool = False) -> tuple[int, str]:
    body, _, signature = value.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(body).encode()):
        raise HTTPException(404)
    store_id, customer, expires = json.loads(base64.urlsafe_b64decode(body))
    if expires < time.time() and not old_is_fine:
        raise HTTPException(410, "This link has expired. Ask the chat for a new one.")
    return store_id, customer


def _cookie(store_id: int, customer: str) -> str:
    return "device-" + hashlib.sha256(f"{store_id}:{customer}".encode()).hexdigest()[:16]


def _telegram_says(data: str, customer: str, bot: str = "TELEGRAM_SHOP_BOT_TOKEN") -> bool:
    """Whether Telegram vouches that the person who opened the page is this customer."""
    bot_token = os.environ.get(bot, "")
    if not (data and bot_token and customer.startswith(("tg-", "test-tg-"))):
        return False
    fields = dict(parse_qsl(data, keep_blank_values=True))
    given = fields.pop("hash", "").encode()
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    for leave_out in ((), ("signature",)):  # Telegram's newer field, in case it is not part of the hash
        said = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()) if k not in leave_out)
        if hmac.compare_digest(given, hmac.new(secret, said.encode(), hashlib.sha256).hexdigest().encode()):
            try:
                person = json.loads(fields["user"])["id"]
                fresh = time.time() - int(fields["auth_date"]) < LASTS
            except (KeyError, TypeError, ValueError):
                return False
            return fresh and str(person) == customer.rsplit("-", 1)[1]
    return False


def _known(request: Request, store_id: int, customer: str) -> bool:
    if _telegram_says(request.headers.get("x-telegram-data", ""), customer):
        return True
    expires, _, signature = request.cookies.get(_cookie(store_id, customer), "").partition(".")
    wanted = _sign(f"device|{store_id}|{customer}|{expires}")
    return expires.isdigit() and int(expires) > time.time() and hmac.compare_digest(signature.encode(), wanted.encode())


def _not_yours(customer: str) -> HTTPException:
    return HTTPException(401, "This link belongs to someone else.", headers={"x-chat": start_link(customer)})


def _own_phone(request: Request, store_id: int, customer: str) -> None:
    """Stop someone holding a forwarded link from seeing or ordering as the customer."""
    if not _known(request, store_id, customer):
        raise _not_yours(customer)


def _claim(value: str) -> bool:
    """Take the link for one browser. False when another already has it."""
    folder = config.VAR_DIR / "shop-claims"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.iterdir():
        if time.time() - old.stat().st_mtime > LASTS:
            old.unlink(missing_ok=True)
    try:
        os.close(os.open(folder / hashlib.sha256(value.encode()).hexdigest()[:32], os.O_CREAT | os.O_EXCL, 0o600))
    except FileExistsError:
        return False
    return True


def start_link(customer: str) -> str:
    """Where someone who was forwarded a link goes to get a chat of their own."""
    if customer.startswith(("tg-", "test-tg-")):
        if not _bot_name:
            try:
                from app.bot import telegram

                _bot_name.append(telegram._call("getMe", {}, bot="shop")["username"])
            except Exception as error:
                log.warning("No bot name: %s", type(error).__name__)
                return ""
        return f"https://t.me/{_bot_name[0]}?start=shop"
    number = chat_link(customer).partition("phone=")[2]
    return f"https://wa.me/{number}?text=hi" if number else ""


@app.post("/s/{value}/open", status_code=204)
def open_link(value: str, request: Request, response: Response):
    """The page's first request. A page preview only reads, so it never takes the link."""
    store_id, customer = _who(value)
    if _known(request, store_id, customer):
        _claim(value)  # so a copy forwarded from now on opens nothing
        return
    # Telegram says who is there, so it needs no first-come rule.
    if customer.startswith(("tg-", "test-tg-")) or not _claim(value):
        raise _not_yours(customer)
    expires = int(time.time()) + KNOWN_FOR
    response.set_cookie(_cookie(store_id, customer), f"{expires}.{_sign(f'device|{store_id}|{customer}|{expires}')}",
                        max_age=KNOWN_FOR, path="/s/", secure=True, httponly=True, samesite="strict")


def public_url() -> str:
    """Where the page can be reached from a phone, or "" when it cannot."""
    if fixed := os.environ.get("SHOP_PUBLIC_URL", "").strip():
        return fixed.rstrip("/")
    path = config.VAR_DIR / "tools" / "shop-tunnel.log"
    found = re.findall(r"https://[a-z0-9.-]+\.trycloudflare\.com", path.read_text()) if path.exists() else []
    url = next((u for u in found if not u.startswith("https://api.")), "")
    # A temporary address is sometimes never published; a dead button is worse than the plain list.
    return url if url and _answers(url) else ""


def _answers(url: str) -> bool:
    if time.time() - _working.get(url, 0) < 300:
        return True
    try:
        probe = urllib.request.Request(f"{url}/s/none.0", headers={"user-agent": "sang-shop/1.0"})
        urllib.request.urlopen(probe, timeout=5, context=ssl.create_default_context(cafile=certifi.where()))
    except urllib.error.HTTPError as error:
        if error.code == 404:  # our own "no such link"
            _working[url] = time.time()
            return True
    except OSError:
        pass
    return False


def link(store_id: int, customer: str) -> str:
    base = public_url()
    return f"{base}/s/{token(store_id, customer)}" if base else ""


# One address for every Telegram customer, behind the Shop button and Browse items. It never expires:
# Telegram signs who opened it, and that person is sent on to their own link.
MENU = """<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Shop</title>
<body style="font:15px system-ui;padding:32px;text-align:center"><p id="say">Opening the shop…</p>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>
fetch("/s/menu/enter", {method: "POST", headers: {"content-type": "application/json"},
  body: JSON.stringify({data: window.Telegram?.WebApp?.initData || ""})})
  .then(r => r.ok ? r.json() : Promise.reject())
  .then(d => location.replace(d.path + location.hash))
  .catch(() => document.getElementById("say").textContent = "Open the shop from your chat with the store.");
</script>"""


class Entry(BaseModel):
    data: str = Field(max_length=4000)


def menu_url() -> str:
    base = os.environ.get("SHOP_PUBLIC_URL", "").strip().rstrip("/") or public_url()
    return f"{base}/s/menu" if base else ""


@app.get("/s/menu", response_class=HTMLResponse)
def menu():
    return HTMLResponse(MENU, headers=HEADERS)


@app.post("/s/menu/enter")
def enter(entry: Entry):
    from app.bot import telegram

    try:
        person = int(json.loads(dict(parse_qsl(entry.data))["user"])["id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(401, "Open the shop from your chat with the store.") from None
    with Session() as db:
        # Nothing is looked up or made until Telegram's signature has been checked.
        found = _telegram_says(entry.data, f"tg-{person}") and telegram.shopper(db, person)
        if not found:
            raise HTTPException(401, "Open the shop from your chat with the store.")
        user, customer = found
        return {"path": f"/s/{token(user.store_id, customer)}"}


OLD_LINK = """<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Shop</title>
<body style="font:16px system-ui;padding:40px 24px;text-align:center"><h2>This link is old</h2>
<p>Get a fresh one from your chat with the store.</p>{button}"""


@app.get("/s/{value}", response_class=HTMLResponse)
def page(value: str, request: Request):
    store_id, customer = _who(value, old_is_fine=True)
    try:
        _who(value)
    except HTTPException:
        # The phone that used this link before goes straight in, so an old button in the chat keeps working.
        if _known(request, store_id, customer):
            return RedirectResponse(f"/s/{token(store_id, customer)}", 303, headers=HEADERS)
        chat = start_link(customer)
        button = f'<a href="{chat}" style="font-weight:700">Open my chat</a>' if chat else ""
        return HTMLResponse(OLD_LINK.replace("{button}", button), 410, headers=HEADERS)
    return HTMLResponse((Path(__file__).parent / "page.html").read_text(), headers=HEADERS)


@app.get("/s/{value}/shop")
def front(value: str, request: Request, response: Response):
    """The store's name, its categories, and the name this customer last ordered under."""
    store_id, customer = _who(value)
    _own_phone(request, store_id, customer)
    response.headers.update(HEADERS)
    with Session() as db:
        rows = db.execute(select(Category.id, Category.name, func.count(Product.id))
                          .join(Product, Product.category_id == Category.id)
                          .where(Category.store_id == store_id, Category.name != "Uncategorised",
                                 *stock.on_sale(store_id))
                          .group_by(Category.id)
                          .order_by(func.count(Product.id).filter(Product.sales_rank <= 500).desc(),
                                    Category.name)).all()
        # Each category's tile shows its best seller that has a photo.
        pictures = dict(db.execute(select(Product.category_id, Product.id)
                                   .where(*stock.on_sale(store_id), Product.image_file != "")
                                   .ext(distinct_on(Product.category_id))
                                   .order_by(Product.category_id, Product.sales_rank.asc().nulls_last(),
                                             Product.id)).all())
        waiting = shop.open_order(db, store_id, customer)
        order = waiting and {"id": waiting.id, "items": [
            f"{li.name} {li.qty.normalize():f} kg" if li.unit == "kg" else f"{li.name} × {li.qty.normalize():f}"
            for li in waiting.lines]}
        mine = shop._chat(db, store_id, customer)["phone"]
        return {"phone": mine, "address": config.STORE_ADDRESS, "store_phone": config.STORE_PHONE,
                "store": db.get(Store, store_id).name, "notice": stock.notice(),
                "name": shop._chat(db, store_id, customer)["name"],
                "order": order,
                "categories": [{"id": i, "name": name, "image": pictures.get(i, 0)} for i, name, _ in rows]}


def _sums(have: list) -> dict:
    """The total of what will be handed over, and how many of those items have a price."""
    priced = [li.qty * li.unit_price for li in have if li.unit_price is not None]
    saved = sum((shop.saving(li.qty, li.unit_price, li.mrp) for li in have), Decimal())
    return {"saved": money(saved) if saved else "", "total": money(sum(priced, Decimal())),
            "priced": len(priced), "unpriced": len(have) - len(priced)}


@app.get("/s/{value}/orders")
def my_orders(value: str, request: Request, response: Response):
    """This customer's own orders, newest first. Nobody else's can be asked for."""
    store_id, customer = _who(value)
    _own_phone(request, store_id, customer)
    response.headers.update(HEADERS)
    # The database keeps local time without a zone; the phone needs the actual moment.
    placed = func.extract("epoch", func.timezone(func.current_setting("TimeZone"), Order.created_at))
    with Session() as db:
        found = db.execute(select(Order, placed).where(Order.store_id == store_id, Order.customer == customer)
                           .order_by(Order.id.desc()).limit(30)).all()
        ids = {li.product_id for order, _ in found for li in order.lines}
        products = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_(ids)))}
        return {"orders": [{
            "id": order.id, "status": order.status, "placed": int(at),
            "lines": [{"id": li.id, "missing": li.missing, "unit": li.unit, "n": f"{li.qty.normalize():f}",
                       "name": li.name, "added": li.added, "category": products[li.product_id].category_id,
                       "image": li.product_id if products[li.product_id].image_file else 0,
                       "qty": f"{li.qty.normalize():f} kg" if li.unit == "kg" else f"{li.qty.normalize():f}",
                       "each": "" if li.unit_price is None else money(li.unit_price),
                       "mrp": money(li.mrp) if shop.saving(li.qty, li.unit_price, li.mrp) else "",
                       "amount": "" if li.unit_price is None else money(li.qty * li.unit_price)}
                      for li in order.lines],
            **_sums([li for li in order.lines if not li.missing])} for order, at in found]}


class Answer(BaseModel):
    line: int
    choice: Literal["remove", "swap"]
    product: int = 0
    qty: str = Field("1", max_length=8)


@app.post("/s/{value}/line")
def answer_missing(value: str, answer: Answer, request: Request):
    """What to do about an item the store does not have."""
    store_id, customer = _who(value)
    _own_phone(request, store_id, customer)
    with Session() as db:
        found = changes.find(db, store_id, customer, answer.line)
        if not found:
            raise HTTPException(409, changes.DONE)
        if answer.choice == "remove":
            message = changes.remove(db, *found)
        else:
            product = stock.sold(db, store_id, answer.product)
            try:
                qty = Decimal(answer.qty)
                usable = product and qty.is_finite() and shop._valid(product, qty)
            except InvalidOperation:
                usable = False
            if not usable:
                raise HTTPException(422, "That item is not available. Choose another.")
            message = changes.swap(db, *found, {product.id: qty})
    tell(customer, message)
    return {"message": message}


def _card(db, product: Product) -> dict:
    price = shop.price_of(db, product)
    offer = price is not None and price < product.mrp
    credit = config.VAR_DIR / "images" / f"{product.image_file}.credit"
    return {"id": product.id, "category": product.category_id, "name": product.name, "pack": product.pack_size,
            "unit": shop.unit_of(product),
            "price": None if price is None else str(price), "mrp": str(product.mrp),
            "price_text": "" if price is None else money(price), "mrp_text": money(product.mrp),
            "off": int((product.mrp - price) * 100 / product.mrp) if offer else 0,
            "image": bool(product.image_file),
            "credit": credit.read_text(encoding="utf-8").strip() if product.image_file and credit.exists() else ""}


@app.get("/s/{value}/products")
def products(value: str, response: Response, category: int = 0, q: str = "", offers: bool = False, start: int = 0):
    store_id, _ = _who(value)
    response.headers.update(HEADERS)
    wanted = [*stock.on_sale(store_id), Product.mrp > 0]
    if category:
        wanted.append(Product.category_id == category)
    for word in re.findall(r"[a-z0-9]+", q.lower())[:6]:
        word = shop.SPELLING.get(word, word)
        wanted.append(func.lower(Product.name).contains(word, autoescape=True))
    if offers:
        live = select(Offer.product_ref).where(Offer.store_id == store_id, Offer.revoked_at.is_(None),
                                               Offer.valid_from <= func.current_date(),
                                               Offer.valid_until >= func.current_date())
        wanted.append(Product.id.in_(live))
    with Session() as db:
        # Items with a picture first, then the best sellers.
        found = db.scalars(select(Product).where(*wanted)
                           .order_by((func.coalesce(Product.image_file, "") == "").asc(),
                                     Product.sales_rank.asc().nulls_last(), Product.name)
                           .offset(max(start, 0)).limit(PAGE + 1)).all()
        return {"items": [_card(db, p) for p in found[:PAGE]], "more": len(found) > PAGE}


@app.get("/s/{value}/image/{product_id}")
def image(value: str, product_id: int):
    store_id, _ = _who(value)
    with Session() as db:
        # Not limited: past orders keep their pictures.
        product = db.get(Product, product_id)
        if not product or product.store_id != store_id or not product.is_active or not product.image_file:
            raise HTTPException(404)
        return thumbnail(product)


def thumbnail(product: Product) -> FileResponse:
    """A small copy of the product's photo, made once."""
    if not product.image_file:
        raise HTTPException(404)
    source = config.VAR_DIR / "images" / product.image_file
    if not source.exists():
        raise HTTPException(404)
    small = config.VAR_DIR / "thumbs" / f"{source.stem}-{int(source.stat().st_mtime)}.jpg"
    if not small.exists():
        small.parent.mkdir(parents=True, exist_ok=True)
        picture = Image.open(source).convert("RGBA")
        flat = Image.new("RGB", picture.size, "white")
        flat.paste(picture, mask=picture.getchannel("A"))
        flat.thumbnail((360, 360))
        flat.save(small, "JPEG", quality=82)
    return FileResponse(small, media_type="image/jpeg", headers={"cache-control": "private, max-age=60"})


class Line(BaseModel):
    id: int
    qty: str = Field(max_length=8)


class Basket(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    phone: str = Field(min_length=10, max_length=20)
    items: list[Line] = Field(min_length=1, max_length=60)


def chat_link(customer: str) -> str:
    """An address that brings the phone back to the WhatsApp chat, to close the page after an order."""
    if not customer.startswith("test-wa-"):  # Telegram closes its own panel
        return ""
    if not _chat_number:
        try:
            from app.bot import kapso

            numbers = kapso._call("GET", f"{kapso.API}/platform/v1/whatsapp/phone_numbers")["data"]
            shown = next(n["display_phone_number"] for n in numbers if n.get("kind") == "sandbox")
            _chat_number.append(re.sub(r"\D", "", shown))
        except Exception as error:  # the order is saved either way
            log.warning("No chat number: %s", type(error).__name__)
            return ""
    return f"whatsapp://send?phone={_chat_number[0]}"


def tell(customer: str, message: str, buttons: list[tuple[str, str]] | tuple = ()) -> bool:
    """Send a message to the customer's own chat, with any (id, title) buttons to answer it."""
    reply = {"type": "text", "text": message}
    if buttons:
        reply = {"type": "buttons", "text": message, "buttons": [{"id": b, "title": t} for b, t in buttons]}
    try:
        if customer.startswith("test-wa-"):
            from app.bot import kapso

            numbers = kapso._call("GET", f"{kapso.API}/platform/v1/whatsapp/phone_numbers")["data"]
            number = next(n["phone_number_id"] for n in numbers if n.get("kind") == "sandbox")
            for part in kapso.with_feedback([reply]):
                kapso._send(number, customer.removeprefix("test-wa-"), part)
        elif customer.startswith(("test-tg-", "tg-")):
            from app.bot import telegram

            telegram._bot = "shop"
            telegram._send(int(customer.rsplit("-", 1)[1]), reply)
        else:
            return False
    except Exception as error:  # an order is saved either way
        log.warning("Could not message the chat: %s %s", type(error).__name__, getattr(error, "code", ""))
        return False
    return True


class Note(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@app.post("/s/{value}/feedback", status_code=204)
def tell_us(value: str, note: Note, request: Request):
    store_id, customer = _who(value)
    _own_phone(request, store_id, customer)
    if not note.message.strip():
        raise HTTPException(422, "Write your message first.")
    with Session() as db:
        name = shop._chat(db, store_id, customer)["name"]
        if not feedback.save(db, store_id, customer, name, note.message.strip()):
            raise HTTPException(429, "Too many messages in an hour. Please try again later.")


@app.post("/s/{value}/order", status_code=201)
def order(value: str, basket: Basket, request: Request, response: Response):
    store_id, customer = _who(value)
    _own_phone(request, store_id, customer)
    response.headers.update(HEADERS)
    recent = _orders[customer] = [t for t in _orders[customer] if time.time() - t < 3600]
    if len(recent) >= 6:
        raise HTTPException(429, "Too many orders in an hour. Please message the store.")
    with Session() as db:
        cart = {}
        for line in basket.items:
            product = stock.sold(db, store_id, line.id)
            try:
                qty = Decimal(line.qty)
                usable = product and qty.is_finite() and shop._valid(product, qty)
            except InvalidOperation:
                usable = False
            if not usable:
                raise HTTPException(422, "An item or quantity is not available. Remove it and try again.")
            cart[product.id] = qty
        chat = shop._chat(db, store_id, customer)
        name, phone = basket.name.strip(), shop.mobile(basket.phone)
        if not name:
            raise HTTPException(422, "Write your name for pickup.")
        if not phone:
            raise HTTPException(422, "Write your 10-digit mobile number.")
        chat.update(cart=cart, name=name, phone=phone)
        replies = shop._place(db, store_id, customer, chat)
        thanks = replies[0]["text"]
    recent.append(time.time())
    tell(customer, thanks)
    if customer.startswith("tg-"):
        for extra in (r for r in replies[1:] if r["type"] == "url"):
            try:
                from app.bot import telegram

                telegram._bot = "shop"
                telegram._send(int(customer.removeprefix("tg-")), extra)
            except Exception as error:
                log.warning("Could not send the owner button: %s", type(error).__name__)
    return {"message": thanks, "back": chat_link(customer)}


def main() -> None:
    from app.shop import manage  # the owner's pages; it builds on this module

    app.include_router(manage.router)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    # The address holds the token, so requests are not logged.
    # Inside a container it must listen beyond itself; the server's web proxy is still the only way in.
    uvicorn.run(app, host=os.environ.get("SHOP_HOST", "127.0.0.1"), port=PORT, access_log=False)


if __name__ == "__main__":
    main()
