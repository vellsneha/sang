"""Orders for the store, and a test version of the customer chat."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog.routes import audit
from app.core import config, identity
from app.core.translate import translate
from app.db.core import session
from app.db.models_core import Customer, Feedback, Order
from app.shop import changes, service

router = APIRouter(prefix="/api")
NEXT = {"new": ("accepted", "rejected"), "accepted": ("ready", "rejected"), "ready": ("collected", "rejected")}


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=200)


class Status(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str


@router.post("/shop/test-message")
def test_message(body: Message, who=Depends(identity.require_owner), db: Session = Depends(session)):
    return {"replies": service.handle(db, who["store_id"], f"test-{who['user_id']}", body.text)}


@router.post("/shop/test-voice")
async def test_voice(file: UploadFile, who=Depends(identity.require_owner), db: Session = Depends(session)):
    audio = await file.read(2_000_001)
    mime = (file.content_type or "").split(";")[0]
    if not mime.startswith("audio/") or not 0 < len(audio) <= 2_000_000:
        raise HTTPException(422, "Send a voice recording of up to 30 seconds")
    if not service.ai.voice_available():
        raise HTTPException(503, "Voice needs SARVAM_API_KEY in .env")
    return {"replies": await run_in_threadpool(service.handle_voice, db, who["store_id"],
                                               f"test-{who['user_id']}", audio, mime)}


def _json(order: Order) -> dict:
    have = [line for line in order.lines if not line.missing]
    priced = [line.unit_price * line.qty for line in have if line.unit_price is not None]
    waiting = len(have) < len(order.lines)  # cannot be handed over until the customer answers
    return {
        "id": order.id, "customer_name": order.customer_name, "customer_phone": order.customer_phone,
        "status": order.status,
        "test": order.customer.startswith("test-"), "created_at": order.created_at.isoformat(),
        "next": [s for s in NEXT.get(order.status, ())
                 if not (waiting and s in ("ready", "collected"))],
        "total": str(sum(priced, start=0)),
        "saved": str(sum((service.saving(line.qty, line.unit_price, line.mrp)
                          for line in have), start=Decimal()).quantize(Decimal("0.01"))),
        "complete": len(priced) == len(have),
        "lines": [{"id": line.id, "missing": line.missing, "name": line.name,
                   "qty": f"{line.qty.normalize():f}", "unit": line.unit,
                   "unit_price": None if line.unit_price is None else str(line.unit_price),
                   "mrp": str(line.mrp) if service.saving(line.qty, line.unit_price, line.mrp) else None,
                   "added": line.added} for line in order.lines],
    }


@router.get("/orders")
def orders(who=Depends(identity.current), db: Session = Depends(session)):
    rows = db.scalars(select(Order).where(Order.store_id == who["store_id"]).order_by(Order.id.desc()).limit(100))
    return [_json(o) for o in rows]


@router.post("/orders/{order_id}/status")
def set_status(order_id: int, body: Status, who=Depends(identity.current), db: Session = Depends(session)):
    order = db.get(Order, order_id)
    if not order or order.store_id != who["store_id"]:
        raise HTTPException(404, "Order not found")
    if body.status not in NEXT.get(order.status, ()):
        raise HTTPException(409, "That change is not possible for this order")
    if body.status in ("ready", "collected") and any(line.missing for line in order.lines):
        raise HTTPException(409, "Waiting for the customer to answer about an item that is not available")
    order.status = body.status
    audit(db, who, f"order.{body.status}", "order", order.id)
    db.commit()
    _tell_customer(db, order)
    return _json(order)


class Missing(BaseModel):
    model_config = ConfigDict(extra="forbid")
    missing: bool


@router.post("/orders/{order_id}/lines/{line_id}")
def set_missing(order_id: int, line_id: int, body: Missing, who=Depends(identity.current),
                db: Session = Depends(session)):
    order = db.get(Order, order_id, with_for_update=True)
    if not order or order.store_id != who["store_id"]:
        raise HTTPException(404, "Order not found")
    line = next((line for line in order.lines if line.id == line_id), None)
    if not line or order.status not in changes.OPEN:
        raise HTTPException(409, "That item has already changed")
    audit(db, who, "order.item_missing" if body.missing else "order.item_found", "order", order.id)
    told = changes.ask(db, order, line, body.missing)
    return {**_json(order), "told": told}


NEWS = {"accepted": "Your order #{} has been accepted by the store.",
        "ready": "Your order #{} is ready for pickup. Pay when you collect.",
        "collected": "Order #{}: collected and paid. Thank you!",
        "rejected": "Sorry, the store has cancelled your order #{}."}


def _tell_customer(db: Session, order: Order) -> None:
    """The news in the customer's own chat and language. The status is saved whether or not it arrives."""
    from app.shop import web  # it builds on this module's neighbours

    message = NEWS[order.status].format(order.id)
    if order.status != "rejected":
        message += "\n\n" + service.bill(order.lines)
    if order.status in ("accepted", "ready") and service.reach():
        message += "\n\n" + service.reach()
    known = order.customer_id and db.get(Customer, order.customer_id)
    if known and known.language != "en":
        message = translate(message, known.language,
                            (order.customer_name, config.STORE_ADDRESS, config.STORE_PHONE,
                             *(line.name for line in order.lines)))
    web.tell(order.customer, message)


@router.get("/feedback")
def customer_messages(who=Depends(identity.require_owner), db: Session = Depends(session)):
    rows = db.scalars(select(Feedback).where(Feedback.store_id == who["store_id"])
                      .order_by(Feedback.done, Feedback.id.desc()).limit(100))
    return [{"id": f.id, "name": f.customer_name, "message": f.message, "done": f.done,
             "test": f.customer.startswith("test-"), "created_at": f.created_at.isoformat()} for f in rows]


@router.post("/feedback/{feedback_id}/done")
def handled(feedback_id: int, who=Depends(identity.require_owner), db: Session = Depends(session)):
    note = db.get(Feedback, feedback_id)
    if not note or note.store_id != who["store_id"]:
        raise HTTPException(404, "Message not found")
    note.done = True
    audit(db, who, "feedback.done", "feedback", note.id)
    db.commit()
    return {"ok": True}
