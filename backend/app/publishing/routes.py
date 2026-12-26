"""The only path from internal data to marketing: an owner approves a price,
and named public fields are copied into marketing.publishable_offers."""

from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.catalog.routes import audit, get_product
from app.core import identity
from app.db.core import session
from app.db.models_core import PriceHistory, Product, Store
from app.db.models_marketing import Offer

router = APIRouter(prefix="/api")


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int
    selling_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    valid_from: date
    valid_until: date
    mrp_checked: bool
    in_stock: bool


def _revoke(db: Session, store_id: int, product_id: int) -> None:
    db.execute(update(Offer).where(Offer.store_id == store_id, Offer.product_ref == product_id,
                                   Offer.revoked_at.is_(None)).values(revoked_at=datetime.now()))


@router.post("/offers", status_code=201)
def approve(body: Approval, who=Depends(identity.require_owner), db: Session = Depends(session)):
    product = get_product(db, who, body.product_id)
    if not product.is_active:
        raise HTTPException(422, "This product is inactive")
    if body.selling_price > product.mrp:
        raise HTTPException(422, "The selling price cannot be above MRP")
    if not (body.mrp_checked and body.in_stock):
        raise HTTPException(422, "Confirm the MRP on the shelf and that the item is in stock")
    if body.valid_until < body.valid_from or body.valid_until < date.today():
        raise HTTPException(422, "Check the offer dates")

    db.add(PriceHistory(product_id=product.id, previous_price=product.current_selling_price,
                        new_price=body.selling_price, changed_by=who["user_id"]))
    product.current_selling_price = body.selling_price
    _revoke(db, who["store_id"], product.id)
    # Field by field on purpose. Never serialize the product record.
    offer = Offer(store_id=who["store_id"], store_name=db.get(Store, who["store_id"]).name,
                  product_ref=product.id, product_name=product.name, brand=product.brand,
                  pack_size=product.pack_size, sold_by=product.sold_by,
                  selling_price=body.selling_price, mrp=product.mrp, image_file=product.image_file,
                  valid_from=body.valid_from, valid_until=body.valid_until, approved_by=who["user_id"])
    db.add(offer)
    db.flush()
    audit(db, who, "price.approve", "product", product.id)
    db.commit()
    return {"id": offer.id}


@router.post("/offers/{offer_id}/revoke")
def revoke(offer_id: int, who=Depends(identity.require_owner), db: Session = Depends(session)):
    offer = db.get(Offer, offer_id)
    if not offer or offer.store_id != who["store_id"]:
        raise HTTPException(404, "Offer not found")
    offer.revoked_at = offer.revoked_at or datetime.now()
    audit(db, who, "offer.revoke", "offer", offer.id)
    db.commit()
    return {"ok": True}


@router.get("/price-changes")
def price_changes(who=Depends(identity.require_owner), db: Session = Depends(session)):
    """Approved prices that still have to be typed into the POS."""
    rows = db.execute(select(PriceHistory, Product).join(Product, Product.id == PriceHistory.product_id)
                      .where(Product.store_id == who["store_id"], PriceHistory.pos_confirmed_at.is_(None))
                      .order_by(PriceHistory.id.desc()).limit(100))
    return [{"id": h.id, "product": p.name, "sku": p.sku, "new_price": str(h.new_price),
             "previous_price": None if h.previous_price is None else str(h.previous_price)} for h, p in rows]


@router.post("/price-changes/{change_id}/pos-confirmed")
def pos_confirmed(change_id: int, who=Depends(identity.require_owner), db: Session = Depends(session)):
    change = db.get(PriceHistory, change_id)
    if not change:
        raise HTTPException(404, "Not found")
    get_product(db, who, change.product_id)
    change.pos_confirmed_at = datetime.now()
    audit(db, who, "price.pos_confirmed", "price_history", change.id)
    db.commit()
    return {"ok": True}
