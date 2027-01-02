"""An item the store does not have: the owner asks, and the customer removes it or picks another."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import config
from app.core.translate import translate
from app.db.models_core import Customer, Order, OrderLine, Product
from app.shop import service

OPEN = ("new", "accepted", "ready")
DONE = "That order has already been updated."


def ask(db: Session, order: Order, line: OrderLine, missing: bool) -> bool:
    """Mark the line and tell the customer. False when their chat could not be reached."""
    if line.missing == missing:
        return True
    line.missing = missing
    db.commit()
    if not missing:
        return _tell(db, order, f"Good news: {line.name} is available after all, for order #{order.id}.", [])
    only = len(order.lines) == 1
    message = (f"Sorry, {line.name} is not available for your order #{order.id}.\n"
               + ("It is the only item. Would you like something else instead, or should we cancel the order?" if only
                  else "Would you like something else instead, or should we remove it?"))
    return _tell(db, order, message, [(f"gone:swap:{line.id}", "Choose another"),
                                      (f"gone:remove:{line.id}", "Cancel order" if only else "Remove it")])


def _tell(db: Session, order: Order, message: str, buttons: list) -> bool:
    from app.shop import web  # it builds on this module

    known = order.customer_id and db.get(Customer, order.customer_id)
    if known and known.language != "en":
        keep = (order.customer_name, config.STORE_ADDRESS, config.STORE_PHONE, *(li.name for li in order.lines))
        message = translate(message, known.language, keep)
        buttons = [(b, translate(title, known.language)[:20]) for b, title in buttons]
    return web.tell(order.customer, message, buttons)


def find(db: Session, store_id: int, customer: str, line_id: int) -> tuple[Order, OrderLine] | None:
    """A line this customer has still to answer about."""
    line = db.get(OrderLine, line_id)
    order = line and db.get(Order, line.order_id, with_for_update=True)
    if not order or (order.store_id, order.customer) != (store_id, customer):
        return None
    db.refresh(line)
    return (order, line) if line.missing and order.status in OPEN else None


def remove(db: Session, order: Order, line: OrderLine) -> str:
    name = line.name
    if len(order.lines) == 1:  # nothing would be left
        order.status = "rejected"
        db.commit()
        service.alert_store(db, order.store_id, f"{order.customer_name} cancelled order #{order.id}: "
                                                f"{name} was not available.")
        return f"Your order #{order.id} is cancelled."
    _drop(db, order, line)
    service.alert_store(db, order.store_id, f"{order.customer_name} removed {name} from order #{order.id}.\n\n"
                                            + service.bill(order.lines))
    return f"Removed {name} from order #{order.id}.\n\n{service.bill(order.lines)}"


def swap(db: Session, order: Order, line: OrderLine, new: dict[int, Decimal]) -> str:
    """Put the chosen items where the missing one was."""
    name, added = line.name, []
    for product_id, qty in new.items():
        p = db.get(Product, product_id)
        added.append(service.label(p))
        order.lines.append(OrderLine(product_id=p.id, name=service.label(p), qty=qty, unit=service.unit_of(p),
                                     unit_price=service.price_of(db, p), mrp=p.mrp, added=True))
    if order.status == "ready":  # it has to be packed again
        order.status = "accepted"
    _drop(db, order, line)
    what = f"{name} with {', '.join(added)} in order #{order.id}"
    service.alert_store(db, order.store_id, f"{order.customer_name} replaced {what}.\n\n{service.bill(order.lines)}")
    return f"Replaced {what}.\n\n{service.bill(order.lines)}"


def _drop(db: Session, order: Order, line: OrderLine) -> None:
    db.flush()
    db.delete(line)
    db.commit()
    db.refresh(order, ["lines"])
