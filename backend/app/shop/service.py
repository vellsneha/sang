"""The customer's shopping chat: search, browse, cart, pickup order.

Buttons, numbers and short item names are handled here. Other messages go to
app.shop.ai to be interpreted; every item and price still comes from here.

Each customer has a record at the store: name, language and orders. Carts are
kept in memory, so a restart empties them."""

import re
import time
import uuid
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.bot import demo
from app.bot.parse import SIZE, size_key
from app.core import config
from app.core.config import VAR_DIR
from app.core.translate import LANGUAGES, script_of, translate
from app.db.models_core import Category, Customer, Order, OrderLine, Product
from app.db.models_marketing import Offer
from app.marketing.render import money
from app.shop import ai, feedback, stock, voice
from app.shop import match as matching

PAGE = 9  # WhatsApp lists hold ten rows; the tenth is "More"
EXPIRY = 2 * 60 * 60
FILLER = set("a an the i we me my want wanted need needed order buy get do does you have has is are there any some "
             "of for to in on please pls plz price prices rate cost how much what send give show can could would "
             "like and one".split())
GREETINGS = {"hi", "hii", "hello", "hey", "menu", "start", "namaste", "namaskaram", "vanakkam"}
# Everyday words -> how this store's catalogue spells them.
SPELLING = {"jaggery": "jagari", "groundnut": "ground"}
# Typing any of these starts a message to the owner.
FEEDBACK = {"feedback", "complaint", "complain", "suggestion", "help"}
# Typing any of these opens the list of languages.
LANGUAGE_REQUESTS = {"language", "languages", "change language", "भाषा", "భాష", "மொழி", "ಭಾಷೆ", "ഭാഷ", "ভাষা", "ભાષા",
                     "ਭਾਸ਼ਾ", "ଭାଷା", "زبان"}
_chats: dict[tuple[int, str], dict] = {}
STATUS = {"new": "waiting for the store", "accepted": "accepted", "ready": "ready for pickup",
          "collected": "collected", "rejected": "cancelled by the store"}


def say(text: str, buttons: list[tuple[str, str]] = ()) -> dict:
    reply = {"type": "text", "text": text}
    if buttons:
        reply.update(type="buttons", buttons=[{"id": i, "title": t[:20]} for i, t in buttons])
    return reply


def pick(chat: dict, text: str, rows: list[tuple[str, str, str]]) -> dict:
    """A tappable list. Typing the row's number works too."""
    chat["rows"] = [i for i, _, _ in rows]
    return {"type": "list", "text": text,
            "rows": [{"id": i, "title": t[:24], "description": d[:72]} for i, t, d in rows]}


def price_of(db: Session, product: Product) -> Decimal | None:
    """Only a price the owner has set. Otherwise the store confirms it at pickup."""
    offers = db.scalars(select(Offer).where(Offer.store_id == product.store_id, Offer.product_ref == product.id)
                        .order_by(Offer.id.desc())).all()
    today = date.today()
    for o in offers:
        if o.revoked_at is None and o.valid_from <= today <= o.valid_until:
            return o.selling_price
    price = product.current_selling_price
    # An offer price that has ended is not the everyday price.
    return None if price is None or any(o.selling_price == price for o in offers) else price


def unit_of(product: Product) -> str:
    return "kg" if product.sold_by == "weight" and not product.pack_size else "pack"


def label(product: Product) -> str:
    return f"{product.name} {product.pack_size}".strip()


def price_text(db: Session, product: Product) -> str:
    price = price_of(db, product)
    if price is None:
        return "Price confirmed by the store"
    return f"{money(price)} per kg" if unit_of(product) == "kg" else money(price)


def saving(qty: Decimal, price: Decimal | None, mrp: Decimal | None) -> Decimal:
    """What the customer keeps by paying less than MRP."""
    return (mrp - price) * qty if price is not None and mrp is not None and price < mrp else Decimal()


def priced(name: str, qty: Decimal, unit: str, price: Decimal | None, mrp: Decimal | None = None) -> str:
    """One item with its working: SUGAR 1 kg: 2 × ₹60 = ₹120."""
    count = f"{qty.normalize():f} kg" if unit == "kg" else f"{qty.normalize():f}"
    if price is None:
        return f"{name}: {count} (price to be confirmed)"
    row = f"{name}: {count} × {money(price)} = {money(price * qty)}"
    if saved := saving(qty, price, mrp):
        row += f" (MRP {money(mrp)}, you save {money(saved)})"
    return row


def bill(lines: list) -> str:
    """An order's items, each with its working, and the total."""
    rows = [f"• {line.name}: not available" if line.missing else
            f"• {priced(line.name, line.qty, line.unit, line.unit_price, line.mrp)}" for line in lines]
    lines = [line for line in lines if not line.missing]
    total = sum((line.qty * line.unit_price for line in lines if line.unit_price is not None), Decimal())
    unpriced = sum(line.unit_price is None for line in lines)
    if lines and unpriced == len(lines):
        rows.append("Total: confirmed at pickup")
    else:
        rows.append(f"Total: {money(total)}" + (" plus items priced at pickup" if unpriced else ""))
    if saved := sum((saving(line.qty, line.unit_price, line.mrp) for line in lines), Decimal()):
        rows.append(f"Your savings: {money(saved)}")
    return "\n".join(rows)


def _products(db: Session, store_id: int, *conditions) -> list[Product]:
    return list(db.scalars(select(Product).where(*stock.on_sale(store_id), *conditions)
                           .order_by(Product.sales_rank.asc().nulls_last(), Product.name).limit(100)))


def search(db: Session, store_id: int, message: str) -> list[Product]:
    text = message.lower()
    size = size_key(text)
    words = [w for w in re.findall(r"[a-z0-9]+", SIZE.sub(" ", text, count=1)) if w not in FILLER]
    words = [SPELLING.get(w, w) for w in words]
    if not words:
        return []
    found = _products(db, store_id, *(func.lower(Product.name).contains(w, autoescape=True) for w in words))
    if size:
        found = [p for p in found if size_key(p.pack_size or p.name) == size]
    return sorted(found, key=lambda p: p.name.lower().split() != words)  # exact name first


def mobile(text: str) -> str:
    """The ten digits of an Indian mobile number, or "" when it is not one."""
    digits = re.sub(r"[\s()+.-]", "", text)
    if len(digits) in (11, 12) and digits.startswith(("0", "91")):
        digits = digits[-10:]
    return digits if re.fullmatch(r"[6-9][0-9]{9}", digits) else ""


def reach() -> str:
    """Where the store is and how to call it, as far as they have been set."""
    lines = [("Address", config.STORE_ADDRESS), ("Store phone", config.STORE_PHONE)]
    return "\n".join(f"{what}: {value}" for what, value in lines if value)


def _checkout(db: Session, store_id: int, customer: str, chat: dict) -> list[dict]:
    """Ask for whatever is still missing, then for a yes. Both a name and a mobile number are needed."""
    if not chat["name"]:
        chat["step"] = "name"
        return [say("What name should the order be under?")]
    if not chat["phone"]:
        chat["step"] = "phone"
        return [say("What is your 10-digit mobile number? The store uses it only for your order.")]
    chat["step"] = "confirm"
    waiting = open_order(db, store_id, customer)
    what = f"Add these items to your order #{waiting.id}" if waiting else "Place the order for pickup"
    question = f"{what} under the name {chat['name']}, mobile {chat['phone']}?"
    return [say(question, [("confirm", "Yes, order"), ("details", "Change details"), ("cart", "Back to cart")])]


def _menu(name: str = "") -> dict:
    hello = f"Welcome back, {name}!" if name else "Welcome!"
    demo = f"{stock.notice()} Tap Browse items to see them.\n" if stock.limit() else ""
    where = f"\n\n{reach()}" if reach() else ""
    return say(f"{hello} {demo}Type what you are looking for, for example: sugar or atta 5kg.\nOrders are for pickup; "
               "pay when you collect.\nSend a voice note in any language. Type my orders to see or repeat them, "
               f"or feedback to tell us something.{where}",
               [("browse", "Browse items"), ("cart", "My cart"), ("langs:0", "भाषा / Language")])


def _past(db: Session, chat: dict) -> list[Order]:
    """This customer's own orders, newest first."""
    return list(db.scalars(select(Order).where(Order.customer_id == chat["customer_id"])
                           .order_by(Order.id.desc()).limit(3)))


def _my_orders(db: Session, chat: dict) -> list[dict]:
    orders = _past(db, chat)
    if not orders:
        return [say("You have no orders yet. Type an item name to start.", [("browse", "Browse items")])]
    lines = []
    for order in orders:
        lines.append(f"Order #{order.id}: {STATUS[order.status]}")
        lines += [bill(order.lines), ""]
    return [say("\n".join(lines).strip(), [("reorder", "Order again"), ("browse", "Browse items")])]


def _reorder(db: Session, store_id: int, chat: dict) -> list[dict]:
    """Put the last order's items back in the cart, at today's prices."""
    orders = _past(db, chat)
    if not orders:
        return _my_orders(db, chat)
    for line in orders[0].lines:
        p = stock.sold(db, store_id, line.product_id)
        if p and _valid(p, line.qty):
            chat["cart"][p.id] = line.qty
    chat["step"] = None
    return _cart(db, chat)


def _page(db: Session, chat: dict, heading: str) -> dict:
    ids, start = chat["found"], chat["start"]
    rows = []
    for product_id in ids[start:start + PAGE]:
        p = db.get(Product, product_id)
        rows.append((f"p:{p.id}", label(p), f"{label(p)} · {price_text(db, p)}"))
    if len(ids) > start + PAGE:
        rows.append(("more", "More", "Show more items"))
    return pick(chat, heading, rows)


def _show(db: Session, chat: dict, products: list[Product], heading: str) -> list[dict]:
    chat.update(found=[p.id for p in products], start=0, step=None)
    return [_page(db, chat, heading)]


def _categories(db: Session, store_id: int, chat: dict, start: int) -> dict:
    rows = db.execute(select(Category.id, Category.name, func.count(Product.id))
                      .join(Product, Product.category_id == Category.id)
                      .where(Category.store_id == store_id, Category.name != "Uncategorised",
                             *stock.on_sale(store_id))
                      # Categories with the most best sellers come first.
                      .group_by(Category.id).order_by(func.count(Product.id).filter(Product.sales_rank <= 500).desc(),
                                                      Category.name)).all()
    shown = [(f"cat:{i}", name, name) for i, name, _ in rows[start:start + PAGE]]
    if len(rows) > start + PAGE:
        shown.append((f"cats:{start + PAGE}", "More", "Show more categories"))
    return pick(chat, "Choose a category, or type an item name.", shown)


def _cart(db: Session, chat: dict) -> list[dict]:
    if not chat["cart"]:
        return [say("Your cart is empty. Type an item name to start.", [("browse", "Browse items")])]
    lines, total, unpriced = [], Decimal(0), False
    for number, (product_id, qty) in enumerate(chat["cart"].items(), 1):
        p = db.get(Product, product_id)
        price = price_of(db, p)
        unpriced = unpriced or price is None
        total += 0 if price is None else price * qty
        lines.append(f"{number}. {priced(label(p), qty, unit_of(p), price, p.mrp)}")
    nothing_priced = unpriced and not total
    picked = [(db.get(Product, i), q) for i, q in chat["cart"].items()]
    saved = sum((saving(q, price_of(db, p), p.mrp) for p, q in picked), Decimal())
    lines.append("Total: confirmed at pickup" if nothing_priced else
                 f"Total: {money(total)}" + (" plus items to be confirmed" if unpriced else ""))
    if saved:
        lines.append(f"Your savings: {money(saved)}")
    return [say("Your cart\n" + "\n".join(lines) + "\n\nType remove 1 to drop an item.",
                [("place", "Place order"), ("add-more", "Add more"), ("clear", "Empty cart")])]


def _valid(p: Product, qty: Decimal) -> bool:
    step = Decimal("0.25") if unit_of(p) == "kg" else Decimal(1)
    return 0 < qty <= 50 and qty % step == 0


def _put(chat: dict, p: Product, qty: Decimal) -> str:
    chat["cart"][p.id] = qty
    chat["step"] = None
    amount = f"{qty.normalize():f} kg" if unit_of(p) == "kg" else f"× {qty.normalize():f}"
    return f"Added {label(p)} {amount}."


def _next(db: Session, store_id: int, chat: dict, done: list[str]) -> list[dict]:
    """Work through the items a message asked for, stopping when a choice is needed."""
    while chat["queue"]:
        item = chat["queue"].pop(0)
        if "ids" in item:  # already picked from the shortlist
            found = [db.get(Product, i) for i in item["ids"]]
        else:
            found = search(db, store_id, f"{item['name']} {item['size']}") or search(db, store_id, item["name"])
        # A brand may be known to us without the extra words ("rajni gold oil" is listed as RAJNI GOLD).
        words = item["name"].split()
        if not found and "ids" not in item and len(words) > 2:
            found = search(db, store_id, " ".join(words[:2]))
        if not found:
            done.append(f"I could not find {item['name']}.")
            continue
        qty = Decimal(str(item["quantity"] or 0))
        sized = bool(item["size"]) and size_key(found[0].pack_size) == size_key(item["size"])
        exact = "ids" not in item and sized and found[0].name.lower().split() == item["name"].lower().split()
        sole = len(found) == 1 or exact
        notes = [say(" ".join(done))] if done else []
        if sole and qty and _valid(found[0], qty):
            done.append(_put(chat, found[0], qty))
        elif sole:
            return notes + _ask_quantity(db, chat, found[0])
        else:
            chat["want"] = qty
            return notes + _show(db, chat, found, f"Which {item['name']}?")
    return [say(" ".join(done) + " Type another item, or:",
                [("cart", "View cart"), ("place", "Place order"), ("browse", "Browse items")])]


def _understood(db: Session, store_id: int, customer: str, chat: dict, said: str) -> list[dict] | None:
    meant = ai.interpret(said, customer)
    if not meant:
        return None
    intent = meant["intent"]
    if meant.get("language") in LANGUAGES:  # also Tamil typed in English letters
        chat["language"] = meant["language"]
    if intent == "items" and meant["items"]:
        chat["queue"] = [{"name": str(i["name"])[:60], "size": str(i["size"])[:10], "quantity": i["quantity"]}
                         for i in meant["items"][:8]]
        if matching.available():
            wanted = [(i["name"], i["size"]) for i in chat["queue"]]
            if (picks := matching.choose(db, store_id, ai.scrub(said), wanted, stock.on_sale(store_id))) is not None:
                for item, ids in zip(chat["queue"], picks, strict=False):
                    item["ids"] = ids
        return _next(db, store_id, chat, [])
    if intent == "quantity" and chat["step"] == "qty" and meant["quantity"]:
        return _add(db, store_id, chat, str(meant["quantity"]))
    if intent == "browse":
        return [_categories(db, store_id, chat, 0)]
    if intent == "cart":
        return _cart(db, chat)
    if intent == "checkout":
        return _handle(db, store_id, customer, "place")
    reply = str(meant["reply"]).strip()[:200]
    # Never let the model state a figure.
    if reply and not re.search(r"[\d₹%]", reply):
        return [say(reply, [("browse", "Browse items"), ("cart", "My cart")])]
    return [_menu(chat["name"])]


def _ask_quantity(db: Session, chat: dict, p: Product) -> list[dict]:
    chat.update(step="qty", product=p.id)
    kg = unit_of(p) == "kg"
    buttons = [(f"q:{n}", f"{n} kg" if kg else n) for n in (("0.5", "1", "2") if kg else ("1", "2", "3"))]
    return [say(f"{label(p)}\n{price_text(db, p)}\nHow {'many kg' if kg else 'many'}?", buttons)]


def _add(db: Session, store_id: int, chat: dict, said: str) -> list[dict]:
    p = db.get(Product, chat["product"])
    try:
        qty = Decimal(said.removeprefix("q:").removesuffix("kg").strip())
    except InvalidOperation:
        qty = Decimal(0)
    if not _valid(p, qty):
        hint = "Send a quantity up to 50, such as 2." if unit_of(p) == "pack" else "Send kilos, such as 0.5 or 2."
        return [say(hint)]
    return _next(db, store_id, chat, [_put(chat, p, qty)])


def open_order(db: Session, store_id: int, customer: str, lock: bool = False) -> Order | None:
    """The customer's order that is still waiting to be picked up, if there is one."""
    query = (select(Order).where(Order.store_id == store_id, Order.customer == customer,
                                 Order.status.in_(("new", "accepted", "ready")),
                                 # One the store forgot to close must not collect next week's items.
                                 Order.created_at > func.now() - timedelta(days=2))
             .order_by(Order.id.desc()).limit(1))
    # Locked only while adding, so two sends cannot overwrite each other. Reading must not hold the row.
    return db.scalar(query.with_for_update() if lock else query)


def _place(db: Session, store_id: int, customer: str, chat: dict) -> list[dict]:
    if not (chat["name"] and chat["phone"]):
        return _checkout(db, store_id, customer, chat)
    order = open_order(db, store_id, customer, lock=True)
    adding = order is not None
    if not adding:
        order = Order(store_id=store_id, customer_id=chat["customer_id"], customer=customer)
        db.add(order)
    order.customer_name, order.customer_phone = chat["name"], chat["phone"]
    for product_id, qty in chat["cart"].items():
        p = db.get(Product, product_id)
        price = price_of(db, p)
        same = next((line for line in order.lines if adding and line.added and line.product_id == p.id
                     and line.unit == unit_of(p) and line.unit_price == price and not line.missing), None)
        if same:
            same.qty += qty
        else:
            order.lines.append(OrderLine(product_id=p.id, name=label(p), qty=qty, unit=unit_of(p),
                                         unit_price=price, mrp=p.mrp, added=adding))
    if adding:
        order.status = "new"  # the store has to see and accept what was added
    known = db.get(Customer, chat["customer_id"])
    known.name, known.phone = chat["name"], chat["phone"]
    db.commit()
    wanted = bill([line for line in order.lines if line.added or not adding])
    if adding:
        wanted += "\n\nWhole order:\n" + bill(order.lines)
    receipt = bill(order.lines)
    heading = f"Items added to order #{order.id}" if adding else f"New order #{order.id}"
    chat.update(cart={}, step=None)
    done = (f"Added to your order #{order.id}. The store will confirm it." if adding
            else f"Order #{order.id} has reached the store. They will confirm it.")
    alert = (f"{heading} from {order.customer_name} ({order.customer_phone}):\n{wanted}\n\n"
             "Tap Manage store to handle it.")
    visiting = alert_store(db, store_id, alert)
    replies = [say(f"Thank you, {order.customer_name}. {done} Pay when you pick up.\n\n{receipt}"
                   + (f"\n\n{reach()}" if reach() else ""))]
    if visiting and (url := _owner_side()):  # the demo's other half, one tap away
        replies.append({"type": "url", "text": "Now see this order as the store owner.", "button": "Manage store",
                        "url": url})
    return replies


def alert_store(db: Session, store_id: int, message: str):
    """Tell whoever runs the store. A demo store's news goes to its own visitor, who is returned."""
    if visiting := demo.account(db, store_id):
        feedback.tell(demo.chat_of(visiting), message, store_id)
    else:
        feedback.tell_owner(message, store_id)
    return visiting


def _owner_side() -> str:
    from app.shop import manage  # it builds on this module

    return manage.chat_link()


def _chat(db: Session, store_id: int, customer: str) -> dict:
    chat = _chats.get((store_id, customer))
    if not chat or time.monotonic() - chat["at"] > EXPIRY:
        known = db.scalar(select(Customer).where(Customer.store_id == store_id, Customer.contact == customer))
        if not known:
            known = Customer(store_id=store_id, contact=customer)
            db.add(known)
            db.commit()
        chat = _chats[(store_id, customer)] = {
            "cart": {}, "rows": [], "step": None, "found": [], "start": 0, "queue": [], "want": 0,
            "customer_id": known.id, "name": known.name, "language": known.language,
            # On WhatsApp the chat itself is the customer's number.
            "phone": known.phone or (mobile(customer.removeprefix("test-wa-")) if "-wa-" in customer else "")}
    chat["at"] = time.monotonic()
    return chat


def _keep_language(db: Session, chat: dict) -> None:
    known = db.get(Customer, chat["customer_id"])
    if known.language != chat["language"]:
        known.language = chat["language"]
        db.commit()


def _languages(chat: dict, start: int) -> dict:
    codes = list(LANGUAGES)
    rows = [(f"lang:{c}", LANGUAGES[c], LANGUAGES[c]) for c in codes[start:start + PAGE]]
    if len(codes) > start + PAGE:
        rows.append((f"langs:{start + PAGE}", "More", "More"))
    reply = pick(chat, "Choose your language.", rows)
    reply["keep_rows"] = True  # each name is already in its own language
    return reply


def _translated(chat: dict, replies: list[dict]) -> list[dict]:
    """Replies in the customer's language. Button ids stay as they are."""
    language = chat["language"]
    keep = (chat["name"], chat["phone"], config.STORE_ADDRESS, config.STORE_PHONE,
            "remove 1", "my orders")
    for reply in replies:
        reply["text"] = translate(reply["text"], language, keep)
        for button in reply.get("buttons", []):
            button["title"] = translate(button["title"], language)[:20]
        for row in [] if reply.pop("keep_rows", False) else reply.get("rows", []):
            row["title"] = translate(row["title"], language)[:24]
            row["description"] = translate(row["description"], language)[:72]
    return replies


def handle(db: Session, store_id: int, customer: str, message: str) -> list[dict]:
    chat = _chat(db, store_id, customer)
    said = message.strip().lower()
    named = {name.lower(): code for code, name in LANGUAGES.items()}
    named.update({"hindi": "hi", "telugu": "te", "tamil": "ta", "kannada": "kn", "malayalam": "ml", "marathi": "mr",
                  "bengali": "bn", "gujarati": "gu", "punjabi": "pa", "odia": "od", "urdu": "ur"})
    named.update({f"lang:{code}": code for code in LANGUAGES})
    if said in named:
        chat.update(language=named[said], step=None)
        _keep_language(db, chat)
        return _translated(chat, [_menu(chat["name"])])
    if chat["step"] not in ("name", "phone"):  # a name says nothing about the language wanted
        _by_script(chat, message)
    match = re.fullmatch(r"langs:(\d+)", said)
    if match or said in LANGUAGE_REQUESTS:
        return _translated(chat, [_languages(chat, int(match[1]) if match else 0)])
    replies = _handle(db, store_id, customer, message)
    _keep_language(db, chat)
    return _translated(chat, replies)


def _by_script(chat: dict, message: str) -> None:
    found = script_of(message)
    # Several languages share a script: Marathi is not switched to Hindi.
    if found and script_of(LANGUAGES[chat["language"]]) != found:
        chat["language"] = found


def _handle(db: Session, store_id: int, customer: str, message: str) -> list[dict]:
    replies = _steps(db, store_id, customer, message)
    chat = _chat(db, store_id, customer)
    if chat.get("swap") and chat["cart"]:  # what was just picked is the replacement, not a new basket
        from app.shop import changes  # it builds on this module

        line_id, new = chat["swap"], chat["cart"]
        _end_swap(chat)
        chat.update(step=None, queue=[], want=0)
        found = changes.find(db, store_id, customer, line_id)
        return [say(changes.swap(db, *found, new) if found else changes.DONE)]
    return replies


def _end_swap(chat: dict) -> None:
    """Give back the basket that was set aside while a replacement was chosen."""
    if chat.pop("swap", None):
        chat["cart"] = chat.pop("stash")


def _missing(db: Session, store_id: int, customer: str, chat: dict, choice: str, line_id: int) -> list[dict]:
    """The customer's answer about an item the store does not have."""
    from app.shop import changes  # it builds on this module

    _end_swap(chat)
    found = changes.find(db, store_id, customer, line_id)
    if not found:
        return [say(changes.DONE)]
    if choice == "remove":
        return [say(changes.remove(db, *found))]
    order, line = found
    chat.update(swap=line.id, stash=chat["cart"], cart={}, step=None, queue=[], want=0)
    gone = db.get(Product, line.product_id)
    similar = [p for p in _products(db, store_id, Product.category_id == gone.category_id) if p.id != gone.id]
    heading = f"Tap an item to have instead of {line.name}, or type what you want."
    return _show(db, chat, similar, heading) if similar else [say(heading)]


def _steps(db: Session, store_id: int, customer: str, message: str) -> list[dict]:
    chat = _chat(db, store_id, customer)
    said = message.strip().rstrip(".?!।").strip()  # speech adds punctuation
    low = said.lower()

    if low in FEEDBACK:
        chat["step"] = "feedback"
        return [say("Tell us your complaint or suggestion in one message. It goes to the store owner.",
                    [("cancel", "Cancel")])]
    # Kept as written, and never sent to the AI. A tapped button or a command leaves this step instead.
    if chat["step"] == "feedback" and ":" not in low and low not in GREETINGS | {"cancel", "cart", "browse",
                                                                              "my orders"}:
        chat["step"] = None
        sent = feedback.save(db, store_id, customer, chat["name"], message.strip())
        return [say("Thank you. The store owner has your message." if sent
                    else "You have sent several messages this hour. Please try again later.",
                    [("browse", "Browse items")])]

    asked = ":" not in low and low not in ("cancel", "menu", "cart", "my orders")
    if chat["step"] == "name" and asked:
        chat["name"] = said[:60]
        return _checkout(db, store_id, customer, chat)
    if chat["step"] == "phone" and asked:  # never sent to the AI
        chat["phone"] = mobile(said)
        if not chat["phone"]:
            return [say("That is not a 10-digit mobile number. Please type it again.", [("cart", "Back to cart")])]
        return _checkout(db, store_id, customer, chat)
    if chat["step"] == "qty" and (low.startswith("q:") or re.fullmatch(r"\d+(\.\d+)?\s*(kg)?", low)):
        return _add(db, store_id, chat, low)
    if low.isdigit() and 1 <= int(low) <= len(chat["rows"]):
        low = chat["rows"][int(low) - 1]
    if match := re.fullmatch(r"gone:(remove|swap):(\d+)", low):
        return _missing(db, store_id, customer, chat, match[1], int(match[2]))
    if low in GREETINGS | {"cancel", "cart", "place", "clear", "my orders", "orders"}:
        _end_swap(chat)

    if low in GREETINGS or low == "cancel":
        chat.update(step=None, queue=[], want=0)
        return [_menu(chat["name"])]
    if low in ("my orders", "orders"):
        chat["step"] = None
        return _my_orders(db, chat)
    if low == "reorder":
        return _reorder(db, store_id, chat)
    if low == "rename":
        chat["step"] = "name"
        return [say("What name should the order be under?")]
    if low == "details":
        chat.update(name="", phone="")
        return _checkout(db, store_id, customer, chat)
    if low in ("browse", "add-more"):  # "Add more" stays in the chat, where this cart is
        chat["step"] = None
        return [_categories(db, store_id, chat, 0)]
    if match := re.fullmatch(r"cats:(\d+)", low):
        return [_categories(db, store_id, chat, int(match[1]))]
    if match := re.fullmatch(r"cat:(\d+)", low):
        return _show(db, chat, _products(db, store_id, Product.category_id == int(match[1])), "Popular items here:")
    if low == "more" and chat["found"]:
        chat["start"] += PAGE
        return [_page(db, chat, "More items:")]
    if (match := re.fullmatch(r"p:(\d+)", low)) and (p := stock.sold(db, store_id, int(match[1]))):
        wanted, chat["want"] = chat["want"], 0
        if wanted and _valid(p, wanted):
            return _next(db, store_id, chat, [_put(chat, p, wanted)])
        return _ask_quantity(db, chat, p)
    if low == "cart":
        chat["step"] = None
        return _cart(db, chat)
    if low == "clear":
        chat.update(cart={}, step=None)
        return _cart(db, chat)
    if match := re.fullmatch(r"remove\s+(\d+)", low):
        ids = list(chat["cart"])
        if 1 <= int(match[1]) <= len(ids):
            del chat["cart"][ids[int(match[1]) - 1]]
        return _cart(db, chat)
    if low == "place":
        if not chat["cart"]:
            return _cart(db, chat)
        return _checkout(db, store_id, customer, chat)  # name and number are remembered from last time
    if low in ("confirm", "yes", "ok") and chat["step"] == "confirm" and chat["cart"]:
        return _place(db, store_id, customer, chat)

    found = search(db, store_id, said)
    # With matching set up, the AI reads every request. Without it, a short item name needs no AI.
    unclear = matching.available() or not found or not said.isascii() or len(said.split()) > 3
    unclear = unclear or re.search(r",|\band\b|\d\s*(packet|pack)s?\b", low)
    if unclear and (reply := _understood(db, store_id, customer, chat, said)) is not None:
        return reply
    chat["queue"], chat["want"] = [], 0
    if found:
        return _show(db, chat, found, "Tap an item:") if len(found) > 1 else _ask_quantity(db, chat, found[0])
    sorry = f"I could not find that. {stock.notice()}".strip()
    return [say(f"{sorry} Try a shorter name, or:", [("browse", "Browse items"), ("cart", "My cart")])]


def handle_voice(db: Session, store_id: int, customer: str, audio: bytes, mime: str) -> list[dict]:
    """A voice note is answered in the same language, in writing and, where possible, aloud."""
    heard = ai.transcribe(audio, mime, customer)
    chat = _chat(db, store_id, customer)
    if not heard:
        return _translated(chat, [say("Sorry, I could not hear that. Please try again, or type it.",
                                      [("browse", "Browse items")])])
    spoken = getattr(heard, "language", "")
    if chat["step"] not in ("name", "phone"):
        # One English word, such as a product name, does not mean the customer wants English.
        if spoken in LANGUAGES and (spoken != "en" or len(heard.split()) > 2):
            chat["language"] = spoken
        else:
            _by_script(chat, heard)
    # An order is only placed by tapping, never by a word that may have been misheard.
    if chat["step"] == "confirm" and heard.lower().rstrip(".?!।") in ("yes", "ok", "confirm"):
        replies = [say("Please tap to place the order.", [("confirm", "Yes, order"), ("cart", "Back to cart")])]
    else:
        replies = _handle(db, store_id, customer, str(heard))
    _keep_language(db, chat)
    words = voice.script(replies, chat["name"])  # taken before the replies are translated
    out = [say(f"🎤 “{heard}”"), *_translated(chat, replies)]
    if sound := voice.speak(words, chat["language"]):
        folder = VAR_DIR / "bot"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{store_id}-{uuid.uuid4().hex}.mp3"
        (folder / name).write_bytes(sound)
        out.append({"type": "audio", "file": name})
    return out
