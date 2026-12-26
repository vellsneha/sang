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
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bot import ai
from app.bot.parse import LANGUAGE_WORDS, THEME_WORDS, parse, size_key
from app.core.config import VAR_DIR
from app.db.models_core import Product
from app.db.models_marketing import Background, Offer, OutboundRequest
from app.marketing import cleanup, copy, render, sticker
from app.marketing.providers import background as images
from app.publishing import routes as publishing

DAYS = 7
EXPIRY = 30 * 60
HELP = ("Send the item and your price, for example:\n  sugar 1kg 50, sankranti\n"
        "Themes: clean, fresh, festive, sankranti, ramadan, diwali. Add telugu or hindi to change the language.\n"
        "Or describe a new look, such as: christmas design with snow and red ribbons.")
_chats: dict[int, dict] = {}
_last: dict[int, dict] = {}  # the poster just made, so it can be edited
CAN_CHANGE = ("I can change: the header design, the heading words, the background, the theme, the language "
              "or the price. For example: another header, make it say Christmas Sale, or blue background with stars.")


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


def _find(db: Session, store_id: int, words: list[str], size: str) -> list[Product]:
    query = select(Product).where(Product.store_id == store_id, Product.is_active)
    for word in words:
        query = query.where(func.lower(Product.name).contains(word, autoescape=True))
    found = list(db.scalars(query.order_by(Product.sales_rank.asc().nulls_last(), Product.name).limit(200)))
    if size:
        found = [p for p in found if size_key(p.pack_size or p.name) == size]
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
    look = (f"New design: {chat['design']} (costs about $0.07)" if chat.get("design")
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
    last = _last[who["user_id"]] = {
        "offer": offer.id, "style": chat["style"], "language": chat["language"],
        "headline": chat.get("headline", ""), "header": chat.get("header", render.HEADERS[0]),
        "root": chat.get("root", ""),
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
    offer = db.get(Offer, last["offer"])
    style, language = last["style"], last["language"]
    objective = "category" if style in ("clean", "fresh") else "festival"
    wording = copy.defaults(language, objective)
    wording["headline"] = last["headline"] or wording["headline"]
    campaign = SimpleNamespace(language=language, style=style, header=last["header"], **wording)
    folder = VAR_DIR / "bot"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{who['store_id']}-{uuid.uuid4().hex}"
    render.render_png(render.build_html(campaign, [offer], "status", last["frame"]), "status",
                      folder / f"{name}.png")
    sticker.render_webp(sticker.build_html(offer, style, language), folder / f"{name}.webp")
    frame = last["frame"].name if last["frame"] else None
    last["root"] = last.get("root") or name  # edits of one poster share this
    note = {**last, "user_id": who["user_id"], "frame": frame, "at": time.time_ns()}
    (folder / f"{name}.json").write_text(json.dumps(note))
    cleanup.old_versions(who["store_id"], last["root"])
    return [{"type": "image", "file": f"{name}.png"}, {"type": "sticker", "file": f"{name}.webp"}]


def _wish(who: dict, message: str) -> dict:
    """What change is being asked for."""
    parts = parse(message)
    if parts.price is not None and not parts.words and not parts.size:
        return {"changes": ["price"], "headline": "", "theme": "", "language": "", "design": "", "price": parts.price}
    if wish := ai.edit(message, f"owner-{who['user_id']}"):
        return wish
    # Without the AI, the commonest change still works.
    header = any(w in message.lower() for w in ("header", "heading", "title"))
    return {"changes": ["header" if header else "other"], "headline": "", "theme": "", "language": "",
            "design": "", "price": None}


def _change_pending(db: Session, who: dict, chat: dict, message: str) -> list[dict]:
    """A change to the poster still waiting to be approved. It never touches an earlier one."""
    wish, done = _wish(who, message), []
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
    if "background" in changes and wish["design"]:
        chat["design"] = wish["design"]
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


def _edit(db: Session, who: dict, message: str, last: dict) -> list[dict]:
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
            _chats[who["user_id"]] = again
            ended = text("That offer has ended, so it needs your approval again.")
            return [ended, *_change_pending(db, who, again, message)]
        offer, last["offer"] = live, live.id
        moved = f" The approved price is now {render.money(live.selling_price)}, so I used that."
        again["price"] = live.selling_price
    wish = _wish(who, message)
    changes, done, redraw = wish["changes"], [], False
    if "price" in changes and wish["price"] is not None:
        chat = _chats[who["user_id"]] = {**again, "price": wish["price"]}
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
    replies = [text("Here it is with " + " and ".join(done) + "." + moved), *_draw(db, who, last)] if redraw else []
    if "background" in changes and wish["design"]:
        _chats[who["user_id"]] = {"at": time.monotonic(), "step": "redesign", "design": wish["design"]}
        return replies + [text(f"New background: {wish['design']}. It costs about $0.07. Reply YES or NO.")]
    return replies or [text(CAN_CHANGE)]


def _plain(message: str) -> bool:
    """"sugar 1kg 50, sankranti" needs no AI. Sentences, other scripts and described looks do."""
    item, _, rest = message.lower().partition(",")
    extra = [w for w in rest.split() if w not in THEME_WORDS and w not in LANGUAGE_WORDS]
    return message.isascii() and not extra and len(item.split()) <= 5


def _read(db: Session, who: dict, message: str):
    """Returns (matching products, price, style, language, design)."""
    request = parse(message)
    found = _find(db, who["store_id"], request.words, request.size) if request.words else []
    if found and _plain(message):
        return found, request.price, request.style, request.language, ""
    wish = ai.understand(message, f"owner-{who['user_id']}")
    if not wish:
        return found, request.price, request.style, request.language, ""
    words = wish.item.lower().replace("jaggery", "jagari").split()
    found = _find(db, who["store_id"], words, size_key(wish.size)) if words else []
    return found, wish.price, wish.style or "clean", wish.language or "en", wish.design


def _reply(db: Session, who: dict, message: str, note: dict) -> list[dict] | None:
    """A reply to a particular poster. None means it is really a request for something else."""
    said, parts = message.strip().lower(), parse(message)
    if said in ("yes", "y", "ok", "no", "cancel", "stop"):
        return None
    if parts.price is not None and parts.words:
        found = _find(db, who["store_id"], parts.words, parts.size)
        if found and db.get(Offer, note["offer"]).product_ref not in [p.id for p in found]:
            return None
    _chats.pop(who["user_id"], None)
    _last[who["user_id"]] = note
    return _edit(db, who, message, note)


def handle(db: Session, who: dict, message: str, reply_to: str = "") -> list[dict]:
    if reply_to:
        note = _recall(who["store_id"], reply_to)
        if not note:
            return [text("I do not have the details of that poster. Send the item and price to make it again.")]
        if (replies := _reply(db, who, message, note)) is not None:
            return replies
    chat = _chats.get(who["user_id"])
    if chat and time.monotonic() - chat["at"] > EXPIRY:
        chat = None
    said = message.strip().lower()
    if said in ("no", "cancel", "stop"):
        _chats.pop(who["user_id"], None)
        return [text("Cancelled. Nothing was approved.")]
    if chat:
        chat["at"] = time.monotonic()
        if chat["step"] == "choose" and said.isdigit() and 1 <= int(said) <= len(chat["choices"]):
            return _ask(db, chat, db.get(Product, chat["choices"][int(said) - 1]))
        if chat["step"] == "redesign" and said in ("yes", "y", "ok"):
            _chats.pop(who["user_id"])
            last = _last[who["user_id"]]
            try:
                last["frame"] = _new_frame(db, who, last["style"], chat["design"])
            except images.ProviderError as error:
                return [text(f"I could not make the new design ({error}). Your poster is unchanged.")]
            return [text("Here it is with the new background."), *_draw(db, who, last)]
        if chat["step"] == "confirm" and said in ("yes", "y", "ok"):
            _chats.pop(who["user_id"])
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
    if chat and chat["step"] in ("choose", "price", "confirm") and not _read(db, who, message)[0]:
        return _change_pending(db, who, chat, message)

    pending = chat and chat["step"] in ("choose", "price", "confirm")
    last, said_parts = None if pending else _last.get(who["user_id"]), parse(message)
    if last and said_parts.price is None and not (
            said_parts.words and _find(db, who["store_id"], said_parts.words, said_parts.size)):
        _chats.pop(who["user_id"], None)
        return _edit(db, who, message, last)
    found, price, style, language, design = _read(db, who, message)
    if not parse(message).words and message.isascii():
        return [text(HELP)]
    if not found:
        _chats.pop(who["user_id"], None)
        return [text("I could not find that item. Try fewer words, or check its name in Products.")]
    chat = _chats[who["user_id"]] = {"at": time.monotonic(), "price": price, "style": style,
                                     "language": language, "design": design}
    if len(found) == 1:
        return _ask(db, chat, found[0])
    chat.update(step="choose", choices=[p.id for p in found[:5]])
    lines = [f"{i}. {_label(p)} (MRP {render.money(p.mrp)})" for i, p in enumerate(found[:5], 1)]
    more = "\nNot listed? Add more of the name." if len(found) > 5 else ""
    return [text("Which one? Reply with the number.\n" + "\n".join(lines) + more)]
