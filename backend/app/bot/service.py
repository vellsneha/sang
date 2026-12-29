"""The owner's chat: find the item, confirm the price, then draw.

Nothing is approved until the owner replies YES. No message leaves this machine.
Conversations are kept in memory, so a restart simply starts them again. What
went into each poster is saved beside it, so replying to an old one can edit it."""

import hashlib
import json
import re
import time
import uuid
from datetime import date, timedelta
from decimal import ROUND_FLOOR, Decimal
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bot import ai, demo, reader
from app.bot.parse import (
    LANGUAGE_WORDS,
    THEME_WORDS,
    occasion,
    parse,
    price_list,
    size_key,
    top_count,
)
from app.core.config import VAR_DIR
from app.db.models_core import Product
from app.db.models_marketing import Background, Offer, OutboundRequest
from app.marketing import cleanup, copy, render, sticker
from app.marketing.providers import background as images
from app.publishing import routes as publishing
from app.shop import ai as shop_ai
from app.shop import match

DAYS = 7
EXPIRY = 30 * 60
MOST = 30  # items on one poster; beyond this nothing is readable
HELP = ("Send the item and your price, for example:\n  sugar 1kg 50, sankranti\n"
        "Themes: clean, fresh, festive, sankranti, ramadan, diwali. Add telugu or hindi to change the language.\n"
        "Or describe a new look, such as: christmas design with snow and red ribbons.")
_chats: dict[int, dict] = {}
_last: dict[int, dict] = {}  # the poster just made, so it can be edited
_said: dict[int, list] = {}  # (when, message): the last few, so a correction is understood
CAN_CHANGE = ("I can change: the header design, the heading words, the background, the theme, the language "
              "or the price. For example: another header, make it say Christmas Sale, or blue background with stars.")


def _person(who: dict):
    return who.get("person") or who["user_id"]


def awaiting_yes(who: dict) -> bool:
    """Whether a YES now would approve a price."""
    return _chats.get(_person(who), {}).get("step") in ("confirm", "confirm_many")


def text(message: str) -> dict:
    return {"type": "text", "text": message}


def _note_path(store_id: int, file: str):
    """Where the details of a poster's image or sticker are kept."""
    if not re.fullmatch(rf"{store_id}-[0-9a-f]{{32}}\.(png|webp)", file):
        return None
    return VAR_DIR / "bot" / f"{file.rsplit('.', 1)[0]}.json"


def _recall(store_id: int, file: str) -> dict | None:
    path = _note_path(store_id, file)
    if not path or not path.exists():
        return None
    note = json.loads(path.read_text())
    frame = VAR_DIR / "backgrounds" / note["frame"] if note["frame"] else None
    note["frame"] = frame if frame and frame.exists() else None
    return note


def _sent_path(message_id: str):
    return VAR_DIR / "bot" / f"sent-{hashlib.sha256(message_id.encode()).hexdigest()[:32]}.txt"


def remember_sent(message_id: str, file: str) -> None:
    """Which poster a WhatsApp message carried, so a reply to it can be traced."""
    _sent_path(message_id).write_text(file)


def sent_file(message_id: str) -> str:
    path = _sent_path(message_id)
    return path.read_text() if message_id and path.exists() else ""


def _is_size(product: Product, size: str) -> bool:
    """A loose item with no pack size is priced per kilo."""
    own = size_key(product.pack_size or product.name)
    return own == size or (size == "1kg" and not own and product.sold_by == "weight")


def _find(db: Session, store_id: int, words: list[str], size: str) -> list[Product]:
    if words in (["cashew"], ["cashews"], ["cashew", "nuts"]):  # the stock list says kaju
        words = ["kaju"]
    query = select(Product).where(Product.store_id == store_id, Product.is_active)
    for word in words:
        query = query.where(func.lower(Product.name).contains(word, autoescape=True))
    found = list(db.scalars(query.order_by(Product.sales_rank.asc().nulls_last(), Product.name).limit(200)))
    if size:
        found = [p for p in found if _is_size(p, size)]
    exact = [p for p in found if p.name.lower().split() == words]
    return exact or found


def _label(p: Product) -> str:
    return f"{p.name} {p.pack_size}".strip()


def _ask(db: Session, chat: dict, product: Product) -> list[dict]:
    price = chat["price"]
    if price is None:
        chat.update(step="price", product=product.id)
        return [text(f"{_label(product)}, MRP {render.money(product.mrp)}. What is your selling price?")]
    if price <= 0 or price > product.mrp:
        chat.update(step="price", product=product.id)
        return [text(f"{_label(product)}: the price must be above 0 and not above the MRP of "
                     f"{render.money(product.mrp)}. Send another price.")]
    chat.update(step="confirm", product=product.id, mrp=product.mrp)
    look = (f"New design: {chat['design']}" if chat.get("design")
            else f"{chat['style']} theme")
    until = date.today() + timedelta(days=DAYS)
    return [text(f"{_label(product)}\n{render.money(price)} (MRP {render.money(product.mrp)}, "
                 f"{render.percent_off(product.mrp, price)}% off)\nValid until {until:%d/%m/%Y}\n{look}"
                 "\n\nReply YES if you checked the MRP and it is in stock. "
                 "Send another price to change it, or NO to cancel.")]


def _frame(db: Session, store_id: int, style: str):
    rows = db.scalars(select(Background).where(Background.store_id == store_id, Background.style == style,
                                               Background.format == "status")
                      .order_by(Background.approved.desc(), Background.id.desc())).all()
    for row in rows:
        if (path := VAR_DIR / "backgrounds" / row.file_name).exists():
            return path
    return None


def _new_frame(db: Session, who: dict, style: str, design: str):
    """Ask Gemini for a background and keep it. It gets the theme and the look, nothing else."""
    if who.get("demo") and (refused := demo.may_draw(db, who["store_id"])):
        raise images.ProviderError(refused)
    body = images.payload(images.BackgroundRequest(style=style, format="status"), design)
    db.add(OutboundRequest(store_id=who["store_id"], provider=images.MODEL, payload=body, sent_by=who["user_id"]))
    db.commit()  # recorded even if the call fails
    data, kind = images.generate(body)
    folder = VAR_DIR / "backgrounds"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{kind}"
    (folder / name).write_bytes(data)
    db.add(Background(store_id=who["store_id"], style=style, format="status", file_name=name,
                      created_by=who["user_id"]))
    db.commit()
    return folder / name


def _make(db: Session, who: dict, chat: dict) -> list[dict]:
    product = db.get(Product, chat["product"])
    if product.mrp != chat["mrp"]:  # changed since the owner looked
        return _ask(db, chat, product)
    body = publishing.Approval(product_id=product.id, selling_price=chat["price"], valid_from=date.today(),
                               valid_until=date.today() + timedelta(days=DAYS), mrp_checked=True, in_stock=True)
    offer = db.get(Offer, publishing.approve(body, who, db)["id"])
    frame, problem = None, ""
    if chat.get("design"):
        try:
            frame = _new_frame(db, who, chat["style"], chat["design"])
        except images.ProviderError as error:
            problem = f"I could not make the new design ({error}), so I used a saved one."
    last = _last[_person(who)] = {
        "offer": offer.id, "style": chat["style"], "language": chat["language"],
        "headline": chat.get("headline", ""), "header": chat.get("header", render.HEADERS[0]),
        "root": chat.get("root", ""), "deals": chat.get("deals", []),
        "frame": frame or chat.get("frame") or _frame(db, who["store_id"], chat["style"])}
    notes = ["Approved. Add the image to your Status and forward the sticker to your broadcast list."]
    if problem:
        notes.append(problem)
    elif chat.get("design"):
        notes.append("The new design is saved with your other frames.")
    if not last["frame"]:
        notes.append(f"You have no saved {chat['style']} frame for Status, so I used a plain background.")
    if not offer.image_file:
        notes.append("This item has no photo yet.")
    notes.append("Want a change? Just tell me.")
    return [text(" ".join(notes)), *_draw(db, who, last)]


def _draw(db: Session, who: dict, last: dict) -> list[dict]:
    """The image and sticker for the remembered poster. No new approval or cost."""
    offers = [db.get(Offer, i) for i in last.get("offers") or [last["offer"]]]
    style, language = last["style"], last["language"]
    objective = "category" if style in ("clean", "fresh") else "festival"
    wording = copy.defaults(language, objective)
    wording["headline"] = last["headline"] or wording["headline"]
    campaign = SimpleNamespace(language=language, style=style, header=last["header"], **wording)
    folder = VAR_DIR / "bot"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{who['store_id']}-{uuid.uuid4().hex}"
    render.render_png(render.build_html(campaign, offers, "status", last["frame"]), "status",
                      folder / f"{name}.png")
    if len(offers) == 1:  # a sticker shows a single item
        sticker.render_webp(sticker.build_html(offers[0], style, language), folder / f"{name}.webp")
    frame = last["frame"].name if last["frame"] else None
    last["root"] = last.get("root") or name  # edits of one poster share this
    note = {**last, "user_id": who["user_id"], "frame": frame, "at": time.time_ns()}
    (folder / f"{name}.json").write_text(json.dumps(note))
    cleanup.old_versions(who["store_id"], last["root"])
    drawn = [{"type": "image", "file": f"{name}.png"}]
    return drawn + ([{"type": "sticker", "file": f"{name}.webp"}] if len(offers) == 1 else [])


def _wish(who: dict, message: str) -> dict:
    """What change is being asked for."""
    wish = _asked(who, message)
    headline, design, _ = occasion(message)
    if headline and not re.search(r"\b(say|write)\b", message, re.IGNORECASE):
        added = [c for c in ("headline", "background") if c not in wish["changes"]]
        wish = {**wish, "changes": [c for c in wish["changes"] if c not in ("other", "theme")] + added,
                "headline": wish["headline"] or headline, "design": wish["design"] or design}
    return wish


def _asked(who: dict, message: str) -> dict:
    parts = parse(message)
    if parts.price is not None and not parts.words and not parts.size:
        return {"changes": ["price"], "headline": "", "theme": "", "language": "", "design": "", "price": parts.price}
    if wish := ai.edit(message, f"owner-{who['user_id']}"):
        return wish
    # Without the AI, the commonest change still works.
    header = any(w in message.lower() for w in ("header", "heading", "title"))
    return {"changes": ["header" if header else "other"], "headline": "", "theme": "", "language": "",
            "design": "", "price": None}


def _change_pending(db: Session, who: dict, chat: dict, message: str, wish: dict | None = None) -> list[dict]:
    """A change to the poster still waiting to be approved. It never touches an earlier one."""
    wish, done = wish or _wish(who, message), []
    changes = wish["changes"]
    if "header" in changes:
        chat["header"] = render.HEADERS[(render.HEADERS.index(chat.get("header", render.HEADERS[0])) + 1)
                                        % len(render.HEADERS)]
        done.append("a different header design")
    if "headline" in changes and wish["headline"]:
        if any(mark in wish["headline"] for mark in ("₹", "%", "Rs.")):
            return [text("Leave prices and percentages out of the heading; they come from the approved offer.")]
        chat["headline"] = wish["headline"]
        done.append(f"the heading “{wish['headline']}”")
    if "theme" in changes and wish["theme"]:
        chat.update(style=wish["theme"], design="", frame=None)
        done.append(f"the {wish['theme']} theme")
    if "background" in changes:
        chat["design"] = _look(wish, chat["style"])
        done.append("a new background")
    if "language" in changes and wish["language"]:
        chat["language"] = wish["language"]
        done.append("the new language")
    if "price" in changes and wish["price"] is not None:
        chat["price"] = wish["price"]
        done.append("the new price")
    note = f"Noted: {', '.join(done)}." if done else CAN_CHANGE
    if chat["step"] == "choose":
        return [text(f"{note} Now reply with the item's number, or NO to cancel.")]
    return [text(note), *_ask(db, chat, db.get(Product, chat["product"]))]


def _live(db: Session, store_id: int, product_id: int):
    return db.scalar(select(Offer).where(Offer.store_id == store_id, Offer.product_ref == product_id,
                                         Offer.revoked_at.is_(None), Offer.valid_until >= date.today())
                     .order_by(Offer.id.desc()))


def _look(wish: dict, style: str) -> str:
    """The background to draw, even when the owner did not describe one."""
    return wish["design"] or f"a new {style} look"


def _redesign(db: Session, who: dict, poster: dict, wish: dict) -> tuple[list[str], str]:
    """A new background, made as soon as it is asked for. Returns what was done, or what went wrong."""
    if "background" not in wish["changes"]:
        return [], ""
    try:
        poster["frame"] = _new_frame(db, who, poster["style"], _look(wish, poster["style"]))
    except images.ProviderError as error:
        return [], f"I could not make the new background ({error})."
    return ["a new background"], ""


def _edit_many(db: Session, who: dict, message: str, last: dict, wish: dict | None = None) -> list[dict]:
    offers = [db.get(Offer, i) for i in last["offers"]]
    live = [_live(db, who["store_id"], o.product_ref) for o in offers]
    wish = wish or _wish(who, message)
    changes = wish["changes"]
    if None in live or "price" in changes:  # prices have to be approved again
        chat = _chats[_person(who)] = {
            "at": time.monotonic(), "step": "prices", "products": [o.product_ref for o in offers],
            "style": last["style"], "language": last["language"], "header": last["header"],
            "headline": last["headline"], "frame": last["frame"], "root": last.get("root", ""),
            "design": _look(wish, last["style"]) if "background" in changes else ""}
        return [_price_request(db, chat)]
    last["offers"], last["offer"] = [o.id for o in live], live[0].id
    done = _apply(db, who, last, wish)
    made, problem = _redesign(db, who, last, wish)
    done += made
    replies = [text("Here it is with " + " and ".join(done) + "."), *_draw(db, who, last)] if done else []
    if problem:
        return [text(problem), *replies]
    return replies or [text(CAN_CHANGE)]


def _apply(db: Session, who: dict, poster: dict, wish: dict) -> list[str]:
    """The free changes: header, heading, theme and language. Says what was done."""
    changes, done = wish["changes"], []
    if "header" in changes:
        current = poster.get("header", render.HEADERS[0])
        poster["header"] = render.HEADERS[(render.HEADERS.index(current) + 1) % len(render.HEADERS)]
        done.append("a different header design")
    headline = wish["headline"]
    if "headline" in changes and headline and not any(mark in headline for mark in ("₹", "%", "Rs.")):
        poster["headline"] = headline
        done.append(f"the heading “{headline}”")
    if "theme" in changes and wish["theme"]:
        poster.update(style=wish["theme"], frame=_frame(db, who["store_id"], wish["theme"]))
        done.append(f"the {wish['theme']} theme")
    if "language" in changes and wish["language"]:
        poster["language"] = wish["language"]
        done.append("the new language")
    return done


def _edit(db: Session, who: dict, message: str, last: dict, wish: dict | None = None) -> list[dict]:
    if last.get("offers"):
        return _edit_many(db, who, message, last, wish)
    offer, moved = db.get(Offer, last["offer"]), ""
    again = {"at": time.monotonic(), "step": "confirm", "product": offer.product_ref, "price": offer.selling_price,
             "style": last["style"], "language": last["language"], "design": "", "frame": last["frame"],
             "header": last["header"], "headline": last["headline"],
             "root": last.get("root", "")}
    if offer.revoked_at is not None or offer.valid_until < date.today():
        live = db.scalar(select(Offer).where(Offer.store_id == who["store_id"], Offer.product_ref == offer.product_ref,
                                             Offer.revoked_at.is_(None), Offer.valid_until >= date.today())
                         .order_by(Offer.id.desc()))
        if not live:  # nothing approved now, so it has to be approved again
            _chats[_person(who)] = again
            ended = text("That offer has ended, so it needs your approval again.")
            return [ended, *_change_pending(db, who, again, message)]
        offer, last["offer"] = live, live.id
        moved = f" The approved price is now {render.money(live.selling_price)}, so I used that."
        again["price"] = live.selling_price
    wish = wish or _wish(who, message)
    changes, done, redraw = wish["changes"], [], False
    if "price" in changes and wish["price"] is not None:
        chat = _chats[_person(who)] = {**again, "price": wish["price"]}
        if "background" in changes:
            chat["design"] = _look(wish, chat["style"])
        return _ask(db, chat, db.get(Product, offer.product_ref))
    if "header" in changes:
        last["header"] = render.HEADERS[(render.HEADERS.index(last["header"]) + 1) % len(render.HEADERS)]
        done.append("a different header design (say “another header” for the next one)")
        redraw = True
    if "headline" in changes and wish["headline"]:
        if any(mark in wish["headline"] for mark in ("₹", "%", "Rs.")):
            return [text("Leave prices and percentages out of the heading; they come from the approved offer.")]
        last["headline"], redraw = wish["headline"], True
        done.append(f"the heading “{wish['headline']}”")
    if "theme" in changes and wish["theme"]:
        last["style"], redraw = wish["theme"], True
        last["frame"] = _frame(db, who["store_id"], wish["theme"])
        done.append(f"the {wish['theme']} theme")
    if "language" in changes and wish["language"]:
        last["language"], redraw = wish["language"], True
        done.append("the new language")
    made, problem = _redesign(db, who, last, wish)
    done, redraw = done + made, redraw or bool(made)
    replies = [text("Here it is with " + " and ".join(done) + "." + moved), *_draw(db, who, last)] if redraw else []
    if problem:
        return [text(problem), *replies]
    return replies or [text(CAN_CHANGE)]


def _plain(message: str) -> bool:
    """"sugar 1kg 50, sankranti" needs no AI. Sentences, other scripts and described looks do."""
    item, _, rest = message.lower().partition(",")
    extra = [w for w in rest.split() if w not in THEME_WORDS and w not in LANGUAGE_WORDS]
    return message.isascii() and not extra and len(item.split()) <= 5


def _read(db: Session, who: dict, message: str):
    """Returns (matching products, price, style, language, design, heading, top count)."""
    request = parse(message)
    found = _find(db, who["store_id"], request.words, request.size) if request.words else []
    if found and _plain(message):
        return found, request.price, request.style, request.language, "", "", 0
    wish = ai.understand(message, f"owner-{who['user_id']}")
    if not wish:
        return found, request.price, request.style, request.language, "", "", 0
    words = wish.item.lower().replace("jaggery", "jagari").split()
    found = _find(db, who["store_id"], words, size_key(wish.size)) if words else []
    return (found, wish.price, wish.style or "clean", wish.language or "en", wish.design,
            wish.headline, wish.top)


def _price_request(db: Session, chat: dict, note: str = "") -> dict:
    given = chat.get("given") or [None] * len(chat["products"])
    products = [db.get(Product, i) for i, price in zip(chat["products"], given, strict=False) if price is None]
    lines = "\n".join(f"{i}. {_label(p)} (MRP {render.money(p.mrp)})" for i, p in enumerate(products, 1))
    if len(products) == 1:
        return text(f"{note}{lines}\n\nWhat is your selling price?")
    return text(f"{note}{lines}\n\nSend your {len(products)} selling prices in this order, "
                "separated by spaces or one per line.")


def _start_many(db: Session, who: dict, message: str, count: int) -> list[dict]:
    headline, design, rest = occasion(message)
    request = parse(rest.replace(",", " "))
    products = list(db.scalars(select(Product).where(
        Product.store_id == who["store_id"], Product.is_active, Product.mrp > 0, Product.sales_rank.is_not(None))
        .order_by(Product.sales_rank, Product.name).limit(min(count, MOST))))
    if not products:
        return [text("Your products have no sales ranking yet, so I cannot tell which are the top sellers.")]
    note = ""
    if count > len(products):
        note = f"One poster can show {len(products)} of these, so here are {len(products)}.\n"
    chat = _chats[_person(who)] = {
        "at": time.monotonic(), "step": "prices", "products": [p.id for p in products], "style": request.style,
        "language": request.language, "header": render.HEADERS[0], "headline": headline, "design": design,
        "frame": None, "root": ""}
    return [_price_request(db, chat, f"{note}Your top {len(products)} sellers:\n")]


SPLIT = re.compile(r"\s*(?:,|&|\+|\n|\band\b|\balso\b|और|మరియు)\s*", re.IGNORECASE)
# A price also ends an item: "sugar 1kg 50 kaju 1kg 900". A number before a unit is a size.
AFTER_PRICE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s+"
                         r"(?!(?:kgs?|kilos?|kilograms?|g|gms?|grams?|ml|l|ltr|litres?|liters?|rupees|rs)\b)(?=[^\W\d])",
                         re.IGNORECASE)
FILLER = set("make create add put a an the poster offer with for of at is rupees please both price".split())


def _named(db: Session, who: dict, message: str) -> list[tuple] | None:
    """(name, matches, price) for each item, when two or more are asked for."""
    rest = occasion(message)[2]
    local = []
    for part in SPLIT.split(AFTER_PRICE.sub(r"\1, ", rest)):
        request = parse(part)
        if words := [w for w in request.words if w not in FILLER]:
            local.append((" ".join(words), _find(db, who["store_id"], words, request.size), request.price))
    if len(local) >= 2 and all(matches for _, matches, _ in local):
        return local
    if len(local) < 2 and len(ai.mask(rest)[1]) < 2:
        return None
    wish = ai.understand(message, f"owner-{who['user_id']}")
    if not wish or len(wish.items) < 2:
        return None
    return [(name, _find(db, who["store_id"], name.lower().split(), size_key(size)), price)
            for name, size, price in wish.items]


def _start_named(db: Session, who: dict, message: str, items: list[tuple], wish=None) -> list[dict]:
    missing = [name for name, matches, _ in items if not matches]
    if missing:
        _chats.pop(_person(who), None)
        return [text(f"I could not find: {', '.join(missing)}. Check the name in Products, then send them all again.")]
    headline, design, rest = occasion(message)
    request = parse(rest.replace(",", " "))
    chat = _chats[_person(who)] = {
        "at": time.monotonic(), "step": "pick", "products": [], "given": [], "queue": items[:MOST],
        "style": request.style, "language": request.language, "header": render.HEADERS[0], "headline": headline,
        "design": design, "frame": None, "root": ""}
    if wish:
        chat.update(style=wish.style or "clean", language=wish.language or "en",
                    design=wish.design or design, headline=wish.headline or headline)
    return _next_pick(db, chat)


def _next_pick(db: Session, chat: dict) -> list[dict]:
    """Ask about the next name that matches several products, or move on to prices."""
    while chat["queue"]:
        name, matches, deal = chat["queue"][0]
        if len(matches) > 1:
            chat["choices"] = [p.id for p in matches[:5]]
            lines = "\n".join(f"{i}. {_label(p)} (MRP {render.money(p.mrp)})" for i, p in enumerate(matches[:5], 1))
            return [text(f"Which {name}? Reply with the number.\n{lines}")]
        deal = _as_deal(deal)
        chat["products"].append(matches[0].id)
        chat["given"].append(_work_out(matches[0].mrp, deal))
        chat.setdefault("deals", []).append(deal and [deal[0], str(deal[1])])
        chat["queue"] = chat["queue"][1:]
    chat["step"] = "prices"
    if chat.get("single") and len(chat["products"]) == 1:
        chat["price"] = chat["given"][0]
        return _ask(db, chat, db.get(Product, chat["products"][0]))
    if None not in chat["given"]:
        return _take_prices(db, chat, chat["given"])
    return [_price_request(db, chat)]


def _meant(db: Session, who: dict, message: str):
    """Sarvam's reading of the message and the products meant: (wish, [(name, matches, price)]).
    None when the message needs no AI, or matching is unavailable."""
    plain = parse(message)
    if not match.available() or message.strip().lower() in ("yes", "y", "ok", "no", "cancel", "stop"):
        return None
    if price_list(message) is not None or (plain.price is not None and not plain.words and not plain.size):
        return None
    if not (wish := ai.understand(message, f"owner-{_person(who)}")):
        return None
    wanted = wish.items or (((wish.item, wish.size, wish.price),) if wish.item else ())
    if not wanted:
        return wish, []
    said = shop_ai.scrub(ai.mask(message)[0])
    picks = match.choose(db, who["store_id"], said, [(name, size) for name, size, _ in wanted])
    if picks is None:
        return None
    return wish, [(name, [db.get(Product, i) for i in ids], price)
                  for (name, _, price), ids in zip(wanted, picks, strict=True)]


def _from_meaning(db: Session, who: dict, message: str, chat: dict | None, meant) -> list[dict] | None:
    """Act on what was understood. None leaves it to the steps that change a poster."""
    wish, items = meant
    pending = chat if chat and chat["step"] in ("choose", "price", "confirm") else None
    last = None if pending else _last.get(_person(who))
    if wish.top:
        return _start_many(db, who, message, wish.top)
    if len(items) > 1:
        return _start_named(db, who, message, items, wish)
    if not items:
        if pending:
            return _change_pending(db, who, pending, message)
        if last:
            _chats.pop(_person(who), None)
            return _edit(db, who, message, last)
        return None
    name, found, price = items[0]
    current = pending.get("product") if pending else last and db.get(Offer, last["offer"]).product_ref
    if current in [p.id for p in found] and price is None and not wish.size:
        # About the poster already in hand, such as "change the sugar header".
        return _change_pending(db, who, pending, message) if pending else _edit(db, who, message, last)
    if not found:
        _chats.pop(_person(who), None)
        return [text(f"I could not find {name}. Check the name in Products, or say it another way.")]
    headline, look, _ = occasion(message)
    chat = _chats[_person(who)] = {
        "at": time.monotonic(), "price": price, "style": wish.style or "clean", "language": wish.language or "en",
        "design": wish.design or look, "headline": wish.headline or headline}
    if len(found) == 1:
        return _ask(db, chat, found[0])
    chat.update(step="choose", choices=[p.id for p in found[:5]])
    lines = "\n".join(f"{i}. {_label(p)} (MRP {render.money(p.mrp)})" for i, p in enumerate(found[:5], 1))
    return [text(f"Which {name}? Reply with the number.\n{lines}")]


def _picked(db: Session, chat: dict, number: int) -> list[dict]:
    name, _, price = chat["queue"][0]
    chat["queue"][0] = (name, [db.get(Product, chat["choices"][number - 1])], price)
    return _next_pick(db, chat)


def _summary(db: Session, chat: dict) -> list[dict]:
    products = [db.get(Product, i) for i in chat["products"]]
    lines = "\n".join(f"{i}. {_label(p)}: {render.money(price)} (MRP {render.money(p.mrp)}, "
                      f"{render.percent_off(p.mrp, price)}% off)"
                      for i, (p, price) in enumerate(zip(products, chat["prices"], strict=False), 1))
    heading = f"Heading: {chat['headline']}\n" if chat["headline"] else ""
    look = f"New design: {chat['design']}" if chat["design"] else f"{chat['style']} theme"
    until = date.today() + timedelta(days=DAYS)
    return [text(f"{lines}\n\n{heading}Valid until {until:%d/%m/%Y}\n{look}\n\n"
                 "Reply YES if you checked each MRP and all are in stock, or NO to cancel.")]


def _take_prices(db: Session, chat: dict, prices: list) -> list[dict]:
    products = [db.get(Product, i) for i in chat["products"]]
    given = chat.get("given") or []
    if None in given and len(prices) == given.count(None):  # fill in the ones asked for
        rest = iter(prices)
        prices = [next(rest) if price is None else price for price in given]
    if len(prices) != len(products):
        return [text(f"I need {len(products)} prices and got {len(prices)}. Please send all of them again.")]
    wrong = [f"{i}. {_label(p)} (MRP {render.money(p.mrp)})"
             for i, (p, price) in enumerate(zip(products, prices, strict=False), 1) if price <= 0 or price > p.mrp]
    if wrong:
        return [text("These prices must be above 0 and not above the MRP:\n" + "\n".join(wrong)
                     + "\nPlease send all the prices again.")]
    chat.update(step="confirm_many", prices=prices, mrps=[p.mrp for p in products], given=[])
    return _summary(db, chat)


def _make_many(db: Session, who: dict, chat: dict) -> list[dict]:
    products = [db.get(Product, i) for i in chat["products"]]
    if [p.mrp for p in products] != chat["mrps"]:  # changed since the owner looked
        _chats[_person(who)] = {**chat, "step": "prices"}
        return [_price_request(db, chat, "An MRP has changed.\n")]
    ids = []
    for product, price in zip(products, chat["prices"], strict=False):
        body = publishing.Approval(product_id=product.id, selling_price=price, valid_from=date.today(),
                                   valid_until=date.today() + timedelta(days=DAYS), mrp_checked=True, in_stock=True)
        ids.append(publishing.approve(body, who, db)["id"])
    frame, notes = None, [f"Approved {len(ids)} prices. Here is your poster."]
    if chat["design"]:
        try:
            frame = _new_frame(db, who, chat["style"], chat["design"])
        except images.ProviderError as error:
            notes.append(f"I could not make the new design ({error}), so I used a saved one.")
    last = _last[_person(who)] = {
        "offer": ids[0], "offers": ids, "style": chat["style"], "language": chat["language"],
        "headline": chat["headline"], "header": chat["header"], "root": chat["root"],
        "deals": chat.get("deals", []),
        "frame": frame or chat["frame"] or _frame(db, who["store_id"], chat["style"])}
    missing = sum(not p.image_file for p in products)
    if missing:
        notes.append(f"{missing} of the items have no photo yet.")
    return [text(" ".join(notes)), *_draw(db, who, last)]


def _many(db: Session, who: dict, chat: dict, message: str) -> list[dict] | None:
    """A message while several items wait. None means it is a request for something else."""
    said = message.strip().lower()
    if chat["step"] == "confirm_many" and said in ("yes", "y", "ok"):
        _chats.pop(_person(who))
        try:
            return _make_many(db, who, chat)
        except HTTPException as error:
            return [text(str(error.detail))]
    if (prices := price_list(message)) is not None:
        return _take_prices(db, chat, prices)
    if any(c.isdigit() for c in message):
        return None
    wish = _wish(who, message)
    done = _apply(db, who, chat, wish)
    if "background" in wish["changes"]:
        chat["design"] = _look(wish, chat["style"])
        done.append("a new background")
    note = f"Noted: {', '.join(done)}." if done else CAN_CHANGE
    again = _summary(db, chat) if chat["step"] == "confirm_many" else [_price_request(db, chat)]
    return [text(note), *again]


def _reply(db: Session, who: dict, message: str, note: dict) -> list[dict] | None:
    """A reply to a particular poster. None means it is really a request for something else."""
    said, parts = message.strip().lower(), parse(message)
    if said in ("yes", "y", "ok", "no", "cancel", "stop") or top_count(message):
        return None
    if note.get("offers") and price_list(message) is not None:
        return None
    if parts.price is not None and parts.words:
        found = _find(db, who["store_id"], parts.words, parts.size)
        if found and db.get(Offer, note["offer"]).product_ref not in [p.id for p in found]:
            return None
    _chats.pop(_person(who), None)
    _last[_person(who)] = note
    return _edit(db, who, message, note)


def spoken(db: Session, who: dict, heard: str, reply_to: str = "") -> list[dict]:
    """A spoken request. What was heard is shown, and approving still takes a tap."""
    # Speech comes back punctuated; a comma or full stop would upset the reading of prices.
    said = " ".join(re.sub(r"[,?!।]+(?!\d)|\.(?!\d)", " ", heard).split())[:300]
    echo = text(f"🎤 “{heard}”")
    if said.lower() in ("yes", "ok", "okay", "confirm", "haan", "हाँ", "हां", "అవును") and awaiting_yes(who):
        return [echo, {**text("Please tap to confirm."),
                       "buttons": [{"id": "yes", "title": "Yes"}, {"id": "no", "title": "No"}]}]
    return [echo, *handle(db, who, said, reply_to)]


def _work_out(mrp: Decimal, deal) -> Decimal | None:
    """The selling price. Discounted prices are rounded down to whole rupees."""
    if not deal:
        return None
    kind, value = deal[0], Decimal(deal[1])
    if kind == "price":
        return value
    price = mrp - value if kind == "amount" else mrp * (100 - value) / 100
    return price.to_integral_value(rounding=ROUND_FLOOR)


def _as_deal(value):
    """The quick reader hands over a bare price; the AI reader a (kind, value) pair."""
    if value is None or isinstance(value, tuple | list):
        return value
    return "price", value


WAITING = ("choose", "price", "confirm", "pick", "prices", "confirm_many")


def _draft(db: Session, chat: dict) -> list[tuple]:
    """The poster not yet approved, as (name, matching products, deal) for each item."""
    step, deals = chat["step"], chat.get("deals") or []

    def entry(product_id, price, i):
        product = db.get(Product, product_id)
        deal = deals[i] if i < len(deals) else None
        if price is not None and _work_out(product.mrp, deal) != price:
            deal = ("price", price)  # a price typed since
        return _label(product), [product], deal

    if step == "choose":
        options = [db.get(Product, i) for i in chat["choices"]]
        deal = deals[0] if deals else _as_deal(chat["price"])
        return [(options[0].name, options, deal)]
    if step in ("price", "confirm"):
        return [entry(chat["product"], chat.get("price") if step == "confirm" else None, 0)]
    prices = chat.get("prices") if step == "confirm_many" else chat.get("given")
    prices = prices or [None] * len(chat["products"])
    done = [entry(i, price, n) for n, (i, price) in enumerate(zip(chat["products"], prices, strict=False))]
    return done + (chat["queue"] if step == "pick" else [])


def _finished(db: Session, last: dict) -> list[tuple]:
    """The last finished poster in the same shape."""
    offers = [db.get(Offer, i) for i in last.get("offers") or [last["offer"]]]
    deals = last.get("deals") or []
    entries = []
    for i, offer in enumerate(offers):
        product = db.get(Product, offer.product_ref)
        deal = deals[i] if i < len(deals) else None
        if _work_out(product.mrp, deal) != offer.selling_price:
            deal = ("price", offer.selling_price)
        entries.append((_label(product), [product], deal))
    return entries


def _told(entries: list[tuple]) -> list[dict]:
    """Items as the AI sees them: names, sizes and what the owner said. Never an MRP."""
    told = []
    for n, (name, matches, deal) in enumerate(entries, 1):
        deal = _as_deal(deal)
        item = {"n": n, "name": _label(matches[0]) if len(matches) == 1 else name}
        if deal:
            item[{"price": "price", "percent": "percent_off", "amount": "amount_off"}[deal[0]]] = str(deal[1])
        told.append(item)
    return told


def _question(chat: dict | None, waiting: list[tuple]) -> str:
    if not chat:
        return ""
    if chat["step"] in ("choose", "pick"):
        ids = chat["choices"]
        name, matches, _ = waiting[len(chat.get("products", []))] if chat["step"] == "pick" else waiting[0]
        options = [f"{i}. {_label(p)}" for i, p in enumerate((p for p in matches if p.id in ids), 1)]
        return f"Which {name}? {'; '.join(options)}"
    return {"price": "What is the selling price?", "prices": "What are the selling prices?"}.get(
        chat["step"], "Reply YES to approve, or NO.")


def _wish_from(form) -> dict:
    """A change of looks only, in the shape the editing steps expect."""
    changes = [name for name, wanted in (("header", form.new_header), ("headline", form.heading),
                                         ("theme", form.theme), ("language", form.language),
                                         ("background", form.design)) if wanted]
    return {"changes": changes or ["other"], "headline": form.heading, "theme": form.theme,
            "language": form.language, "design": form.design, "price": None}


def _lookup(db: Session, store_id: int, message: str, items: list) -> list[list[Product]]:
    if items and match.available():
        picks = match.choose(db, store_id, message, [(i.name, i.size) for i in items])
        if picks is not None:
            return [[db.get(Product, i) for i in ids] for ids in picks]
    return [_find(db, store_id, i.name.lower().replace("jaggery", "jagari").split(), size_key(i.size))
            for i in items]


# Words that ask to put something on the poster as well. "and" only joins new items, so it is not one.
ADDING = re.compile(r"\b(add|also|include|plus|too|with|more|as well|aur)\b|\+|भी|और जोड़|కూడా|చేర్చ", re.IGNORECASE)
OTHER_NAMES = ({"jagari", "jaggery", "bellam", "gud"}, {"kaju", "cashew", "cashews"}, {"sugar", "cheeni", "chakkera"})


def _words(name: str) -> set[str]:
    words = set(re.findall(r"[a-z]+", name.lower()))
    return words.union(*(group for group in OTHER_NAMES if group & words))


def _refers(item, entries: list[tuple], said: str) -> bool:
    """Whether the name the AI gave is an item already on the poster, not a different one."""
    if item.n and item.n <= len(entries):
        entries = [entries[item.n - 1]]
    named = set(re.findall(r"[a-z]+", item.name.lower()))
    for name, matches, _ in entries:
        for label in [name, *(_label(p) for p in matches)]:
            words = _words(label)
            first = next(iter(re.findall(r"[a-z]+", label.lower())), "")
            # "atta" is AASHIRVAAD ATTA; "toor dal" is not URAD DAL.
            if named <= words or (first and re.search(rf"\b{first}\b", said, re.IGNORECASE)):
                return True
    return False


def _understand(db: Session, who: dict, message: str, chat: dict | None, earlier: list) -> list[dict] | None:
    """Act on the AI's reading of the message. None when the AI cannot be used."""
    person, said = _person(who), reader.clean(message)
    pending = chat if chat and chat["step"] in WAITING else None
    last = _last.get(person)
    waiting = _draft(db, pending) if pending else []
    finished = _finished(db, last) if last and not pending else []
    context = {"message": said, "earlier": earlier, "waiting": _told(waiting),
               "question": _question(chat, waiting), "poster": _told(finished)}
    form = reader.read(context, f"owner-{who['user_id']}")
    if not form:
        return None
    if form.action == "cancel":
        _chats.pop(person, None)
        return [text("Cancelled. Nothing was approved.")]
    if form.action == "approve" and chat:  # money and prices move only on a plain YES
        return [{**text("Reply YES to confirm."),
                 "buttons": [{"id": "yes", "title": "Yes"}, {"id": "no", "title": "No"}]}]

    base = waiting or finished
    fresh = form.action == "new" and bool(form.items or form.top)
    changed = form.top or form.items or form.deal
    if not changed:
        if form.action == "other" or not (form.new_header or form.heading or form.theme
                                          or form.language or form.design):
            return [text(CAN_CHANGE if base else HELP)]
        wish = _wish_from(form)
        if pending and pending["step"] in ("choose", "price", "confirm"):
            return _change_pending(db, who, pending, message, wish)
        if pending and pending["step"] != "pick":
            done = _apply(db, who, pending, wish)
            if form.design:
                pending["design"] = form.design
                done.append("a new background")
            again = _summary(db, pending) if pending["step"] == "confirm_many" else [_price_request(db, pending)]
            return [text(f"Noted: {', '.join(done)}." if done else CAN_CHANGE), *again]
        if not pending and last:
            return _edit(db, who, message, last, wish)
        return [text(CAN_CHANGE)]

    # Items, prices or discounts: build the list again and ask for approval.
    every = form.deal
    items = list(form.items)
    if base and items and not fresh:
        others = [i for i in items if i.name and not i.remove and not _refers(i, base, said)]
        if others and len(others) == len(items) and not ADDING.search(said):
            fresh = True  # only other items are named: a new poster, not the last one again
        # A number that points at a different item must not keep that item under the new price.
        items = [i._replace(n=None) if i in others else i for i in items]
    if base and not fresh and every and not re.search(rf"(?<![\d.]){every[1]}(?![\d.])", said):
        every = None  # repeated from an earlier message; it must not undo later changes
    entries = [] if fresh else list(base)
    if every:  # first, so that a price given for one item wins over it
        entries = [(name, matches, every) for name, matches, _ in entries]
    new, removed = [], set()
    for item in items:
        if item.n and not fresh and item.n <= len(entries):
            name, matches, deal = entries[item.n - 1]
            entries[item.n - 1] = name, matches, item.deal or deal
            if item.remove:
                removed.add(item.n - 1)
        elif item.name and not item.remove:
            new.append(item)
    entries = [e for i, e in enumerate(entries) if i not in removed]
    found = _lookup(db, who["store_id"], said, new)
    if missing := [item.name for item, matches in zip(new, found, strict=True) if not matches]:
        return [text(f"I could not find: {', '.join(missing)}. Check the name in Products, or say it another way. "
                     "Nothing else has changed.")]
    entries += [(item.name, matches, item.deal or every) for item, matches in zip(new, found, strict=True)]
    note = []
    if form.top:
        products = list(db.scalars(select(Product).where(
            Product.store_id == who["store_id"], Product.is_active, Product.mrp > 0,
            Product.sales_rank.is_not(None)).order_by(Product.sales_rank, Product.name).limit(min(form.top, MOST))))
        if not products:
            return [text("Your products have no sales ranking yet, so I cannot tell which are the top sellers.")]
        entries += [(_label(p), [p], every) for p in products]
        note = [text(f"Your top {len(products)} sellers.")]
    if not entries:
        _chats.pop(person, None)
        return [text(HELP)]
    if len(entries) > MOST:
        entries = entries[:MOST]
        note.append(text(f"One poster can show {MOST} items, so I kept the first {MOST}."))

    before = {} if fresh else pending or last or {}
    headline, look, _ = occasion(message)
    frame = before.get("frame")
    chat = _chats[person] = {
        "at": time.monotonic(), "step": "pick", "products": [], "given": [], "deals": [], "queue": entries,
        "single": len(entries) == 1, "price": None,
        "style": form.theme or before.get("style", "clean"), "language": form.language or before.get("language", "en"),
        "header": before.get("header", render.HEADERS[0]),
        "headline": form.heading or headline or before.get("headline", ""),
        "design": form.design or look or before.get("design", ""),
        "frame": None if form.theme else frame, "root": before.get("root", "")}
    return [*note, *_next_pick(db, chat)]


def _by_code(message: str, chat: dict | None) -> bool:
    """Answers with only one meaning need no AI: YES, a choice number, bare prices."""
    said = message.strip().lower().rstrip(".")
    if not chat:
        return False
    if said in ("yes", "y", "ok"):
        return True
    if chat["step"] in ("choose", "pick"):
        return said.isdigit() and 1 <= int(said) <= len(chat["choices"])
    if chat["step"] in ("prices", "confirm_many"):
        return price_list(message) is not None
    if chat["step"] in ("price", "confirm"):
        reply = parse(said)
        return reply.price is not None and not reply.words and not reply.size and "%" not in said and "off" not in said
    return False


def handle(db: Session, who: dict, message: str, reply_to: str = "") -> list[dict]:
    person = _person(who)
    if reply_to:
        note = _recall(who["store_id"], reply_to)
        if not note:
            return [text("I do not have the details of that poster. Send the item and price to make it again.")]
        if reader.available():  # this poster is now the one being talked about
            _chats.pop(person, None)
            _last[person] = note
        elif (replies := _reply(db, who, message, note)) is not None:
            return replies
    chat = _chats.get(person)
    if chat and time.monotonic() - chat["at"] > EXPIRY:
        chat = None
    said = message.strip().lower()
    recent = [(at, m) for at, m in _said.get(person, []) if time.monotonic() - at < EXPIRY]
    if said in ("no", "cancel", "stop"):
        _chats.pop(person, None)
        _said.pop(person, None)
        return [text("Cancelled. Nothing was approved.")]
    if said in ("yes", "y", "ok"):
        _said.pop(person, None)  # approved: the next message starts afresh
    else:
        _said[person] = [*recent, (time.monotonic(), reader.clean(message))][-reader.RECENT:]
    if (reader.available() and not _by_code(message, chat)
            and (replies := _understand(db, who, message, chat, [m for _, m in recent])) is not None):
        _chats.get(person, {})["at"] = time.monotonic()  # the wait starts again
        return replies
    if count := top_count(message):
        return _start_many(db, who, message, count)
    number = said.rstrip(".")
    if chat and chat["step"] == "pick" and number.isdigit() and 1 <= int(number) <= len(chat["choices"]):
        chat["at"] = time.monotonic()
        return _picked(db, chat, int(number))
    meant = None if _by_code(message, chat) else _meant(db, who, message)
    if meant is not None:
        if (replies := _from_meaning(db, who, message, chat, meant)) is not None:
            return replies
    elif not _by_code(message, chat) and (items := _named(db, who, message)):
        return _start_named(db, who, message, items)
    if chat:
        chat["at"] = time.monotonic()
        if chat["step"] in ("prices", "confirm_many") and (replies := _many(db, who, chat, message)) is not None:
            return replies
        if chat["step"] == "choose" and said.isdigit() and 1 <= int(said) <= len(chat["choices"]):
            return _ask(db, chat, db.get(Product, chat["choices"][int(said) - 1]))
        if chat["step"] == "confirm" and said in ("yes", "y", "ok"):
            _chats.pop(_person(who))
            try:
                return _make(db, who, chat)
            except HTTPException as error:
                return [text(str(error.detail))]
        if chat["step"] in ("price", "confirm"):
            reply = parse(said)
            if reply.price is not None and not reply.words and not reply.size:
                chat["price"] = reply.price
                if said.split()[-1] in THEME_WORDS:
                    chat["style"] = reply.style
                return _ask(db, chat, db.get(Product, chat["product"]))

    # A message naming another item starts a new poster; anything else changes this one.
    said_item = parse(message)
    another = bool(said_item.words and said_item.size and said_item.price is not None)
    waiting = chat and chat["step"] in ("choose", "price", "confirm")
    if not meant and waiting and not another and not _read(db, who, message)[0]:
        return _change_pending(db, who, chat, message)

    pending = chat and chat["step"] in ("choose", "price", "confirm")
    last, said_parts = None if pending else _last.get(_person(who)), parse(message)
    if not meant and last and said_parts.price is None and not (
            said_parts.words and _find(db, who["store_id"], said_parts.words, said_parts.size)):
        _chats.pop(_person(who), None)
        return _edit(db, who, message, last)
    headline, look, rest = occasion(message)
    found, price, style, language, design, heading, top = _read(db, who, rest)
    if top:  # asked in words the quick reader does not know
        replies = _start_many(db, who, message, top)
        if chat := _chats.get(_person(who)):
            chat.update(headline=heading or headline, design=design or look, language=language)
        return replies
    headline, design = heading or headline, design or look
    if not parse(message).words and message.isascii():
        return [text(HELP)]
    if not found:
        _chats.pop(_person(who), None)
        return [text("I could not find that item. Try fewer words, or check its name in Products.")]
    chat = _chats[_person(who)] = {"at": time.monotonic(), "price": price, "style": style,
                                     "language": language, "design": design, "headline": headline}
    if len(found) == 1:
        return _ask(db, chat, found[0])
    chat.update(step="choose", choices=[p.id for p in found[:5]])
    lines = [f"{i}. {_label(p)} (MRP {render.money(p.mrp)})" for i, p in enumerate(found[:5], 1)]
    more = "\nNot listed? Add more of the name." if len(found) > 5 else ""
    return [text("Which one? Reply with the number.\n" + "\n".join(lines) + more)]
