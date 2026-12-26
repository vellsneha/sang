"""Campaigns. Sees only the marketing schema and approved offers."""

import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import identity
from app.core.config import VAR_DIR
from app.db.marketing import session
from app.db.models_marketing import Asset, Background, Campaign, Event, Offer, OutboundRequest, Share
from app.marketing import copy, render
from app.marketing.providers import background as ai
from app.marketing.providers.background import Format, Objective, Style

router = APIRouter(prefix="/api")


def offer_live(offer: Offer) -> bool:
    return offer.revoked_at is None and offer.valid_until >= date.today()


def offer_json(o: Offer) -> dict:
    return {"id": o.id, "product_id": o.product_ref, "product_name": o.product_name, "pack_size": o.pack_size,
            "selling_price": str(o.selling_price), "mrp": str(o.mrp), "valid_from": o.valid_from.isoformat(),
            "valid_until": o.valid_until.isoformat(), "live": offer_live(o)}


@router.get("/offers")
def offers(who=Depends(identity.current), db: Session = Depends(session)):
    rows = db.scalars(select(Offer).where(Offer.store_id == who["store_id"], Offer.revoked_at.is_(None),
                                          Offer.valid_until >= date.today()).order_by(Offer.id.desc()))
    return [offer_json(o) for o in rows]


def _campaign(db: Session, who: dict, campaign_id: int) -> Campaign:
    campaign = db.get(Campaign, campaign_id)
    if not campaign or campaign.store_id != who["store_id"]:
        raise HTTPException(404, "Campaign not found")
    return campaign


def _offers(db: Session, who: dict, ids: list[int]) -> list[Offer]:
    found = {o.id: o for o in db.scalars(select(Offer).where(Offer.id.in_(ids), Offer.store_id == who["store_id"]))}
    if set(ids) - set(found) or not all(offer_live(o) for o in found.values()):
        raise HTTPException(409, "An offer is missing, expired or withdrawn. Edit the campaign's products.")
    return [found[i] for i in ids]


def _detail(db: Session, campaign: Campaign) -> dict:
    offers_ = {o.id: o for o in db.scalars(select(Offer).where(Offer.id.in_(campaign.offer_ids)))}
    assets = db.scalars(select(Asset).where(Asset.campaign_id == campaign.id).order_by(Asset.id))
    shares = db.scalars(select(Share).where(Share.campaign_id == campaign.id).order_by(Share.id))
    stale = not all(i in offers_ and offer_live(offers_[i]) for i in campaign.offer_ids)
    return {
        **{k: getattr(campaign, k) for k in ("id", "name", "objective", "language", "style", "headline",
                                             "body", "terms", "offer_ids", "status")},
        "stale": stale,
        "offers": [offer_json(offers_[i]) for i in campaign.offer_ids if i in offers_],
        "assets": [{"id": a.id, "format": a.format} for a in assets],
        "shares": [{"channel": s.channel, "at": s.at.isoformat()} for s in shares],
    }


class CampaignBody(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    objective: Objective
    language: str = Field(pattern="^(en|te|hi)$")
    style: Style
    offer_ids: list[int] = Field(min_length=1, max_length=6)
    headline: str = Field("", max_length=60)
    body: str = Field("", max_length=140)
    terms: str = Field("", max_length=160)


def _values(db: Session, who: dict, body: CampaignBody) -> dict:
    values = body.model_dump()
    values["offer_ids"] = list(dict.fromkeys(body.offer_ids))
    _offers(db, who, values["offer_ids"])
    for key, value in copy.defaults(body.language, body.objective).items():
        values[key] = values[key] or value
    # Prices belong to approved offers, never to free text.
    if any(mark in values[k] for k in ("headline", "body", "terms") for mark in ("₹", "%", "Rs.")):
        raise HTTPException(422, "Leave prices and percentages out of the wording; they come from approved offers")
    return values


@router.get("/campaigns")
def campaigns(who=Depends(identity.current), db: Session = Depends(session)):
    rows = db.scalars(select(Campaign).where(Campaign.store_id == who["store_id"]).order_by(Campaign.id.desc()))
    return [{"id": c.id, "name": c.name, "status": c.status, "language": c.language,
             "created_at": c.created_at.isoformat()} for c in rows]


@router.post("/campaigns", status_code=201)
def create(body: CampaignBody, who=Depends(identity.current), db: Session = Depends(session)):
    campaign = Campaign(store_id=who["store_id"], created_by=who["user_id"], **_values(db, who, body))
    db.add(campaign)
    db.commit()
    return _detail(db, campaign)


@router.get("/campaigns/{campaign_id}")
def get(campaign_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    return _detail(db, _campaign(db, who, campaign_id))


@router.put("/campaigns/{campaign_id}")
def edit(campaign_id: int, body: CampaignBody, who=Depends(identity.current), db: Session = Depends(session)):
    campaign = _campaign(db, who, campaign_id)
    for key, value in _values(db, who, body).items():
        setattr(campaign, key, value)
    # Any change needs fresh posters and fresh approval.
    campaign.status, campaign.approved_by, campaign.approved_at = "draft", None, None
    db.execute(delete(Asset).where(Asset.campaign_id == campaign.id))
    db.commit()
    return _detail(db, campaign)


@router.post("/campaigns/{campaign_id}/generate-creative")
def generate(campaign_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    campaign = _campaign(db, who, campaign_id)
    offers_ = _offers(db, who, campaign.offer_ids)
    if max(o.valid_from for o in offers_) > min(o.valid_until for o in offers_):
        raise HTTPException(409, "These offers have no date in common")
    folder = VAR_DIR / "assets"
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    approved = {b.format: b for b in db.scalars(select(Background).where(
        Background.store_id == who["store_id"], Background.style == campaign.style, Background.approved))}
    for fmt in render.SIZES:
        if len(offers_) > render.MAX_OFFERS[fmt]:
            continue  # leaving products off silently would mislead
        name = f"{uuid.uuid4().hex}.png"
        art = VAR_DIR / "backgrounds" / approved[fmt].file_name if fmt in approved else None
        render.render_png(render.build_html(campaign, offers_, fmt, art), fmt, folder / name)
        made.append(Asset(campaign_id=campaign.id, format=fmt, file_name=name,
                          provider=ai.MODEL if art else "built-in"))
    db.execute(delete(Asset).where(Asset.campaign_id == campaign.id))
    db.add_all(made)
    campaign.status, campaign.approved_by, campaign.approved_at = "draft", None, None
    db.commit()
    return _detail(db, campaign)


@router.post("/campaigns/{campaign_id}/approve")
def approve(campaign_id: int, who=Depends(identity.require_owner), db: Session = Depends(session)):
    campaign = _campaign(db, who, campaign_id)
    _offers(db, who, campaign.offer_ids)
    if not db.scalar(select(Asset.id).where(Asset.campaign_id == campaign.id).limit(1)):
        raise HTTPException(409, "Generate the posters and check them first")
    campaign.status, campaign.approved_by, campaign.approved_at = "approved", who["user_id"], datetime.now()
    db.add(Event(user_id=who["user_id"], action="approve", campaign_id=campaign.id))
    db.commit()
    return _detail(db, campaign)


def _publishable(db: Session, who: dict, campaign: Campaign) -> None:
    if campaign.status != "approved":
        raise HTTPException(409, "The owner has not approved this campaign")
    _offers(db, who, campaign.offer_ids)


@router.get("/campaigns/{campaign_id}/assets/{asset_id}")
def asset(campaign_id: int, asset_id: int, download: bool = False, who=Depends(identity.current),
          db: Session = Depends(session)):
    campaign = _campaign(db, who, campaign_id)
    item = db.get(Asset, asset_id)
    if not item or item.campaign_id != campaign.id:
        raise HTTPException(404, "Poster not found")
    if download:
        _publishable(db, who, campaign)
    return FileResponse(VAR_DIR / "assets" / item.file_name, media_type="image/png",
                        filename=f"campaign-{campaign.id}-{item.format}.png" if download else None)


class ShareBody(BaseModel):
    channel: str = Field(pattern="^(whatsapp_status|whatsapp_group|whatsapp_direct|other)$")


@router.post("/campaigns/{campaign_id}/shares", status_code=201)
def share(campaign_id: int, body: ShareBody, who=Depends(identity.current), db: Session = Depends(session)):
    """Record a manual share. Nothing is sent from here."""
    campaign = _campaign(db, who, campaign_id)
    _publishable(db, who, campaign)
    db.add(Share(campaign_id=campaign.id, channel=body.channel, recorded_by=who["user_id"]))
    db.commit()
    return _detail(db, campaign)


def _background_json(b: Background) -> dict:
    return {"id": b.id, "style": b.style, "format": b.format, "approved": b.approved}


def _background(db: Session, who: dict, background_id: int) -> Background:
    item = db.get(Background, background_id)
    if not item or item.store_id != who["store_id"]:
        raise HTTPException(404, "Background not found")
    return item


@router.get("/backgrounds")
def backgrounds(style: Style, who=Depends(identity.current), db: Session = Depends(session)):
    """Every saved frame, newest first. Each can be reused on any theme."""
    rows = db.scalars(select(Background).where(Background.store_id == who["store_id"])
                      .order_by(Background.id)).all()
    in_use = {b.file_name for b in rows if b.style == style and b.approved}
    saved = {}
    for b in rows:  # one entry per picture, described by the theme it was made for
        saved.setdefault(b.file_name, b)
    return [{**_background_json(b), "approved": b.file_name in in_use}
            for b in sorted(saved.values(), key=lambda b: b.id, reverse=True)]


class BackgroundBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    style: Style
    format: Format


@router.post("/backgrounds", status_code=201)
def create_background(body: BackgroundBody, who=Depends(identity.require_owner), db: Session = Depends(session)):
    """Costs money, so only the owner can ask."""
    payload = ai.payload(ai.BackgroundRequest(style=body.style, format=body.format))
    db.add(OutboundRequest(store_id=who["store_id"], provider=ai.MODEL, payload=payload, sent_by=who["user_id"]))
    db.commit()  # recorded even if the call fails
    try:
        data, kind = ai.generate(payload)
    except ai.ProviderError as error:
        raise HTTPException(502, str(error)) from None
    folder = VAR_DIR / "backgrounds"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{kind}"
    (folder / name).write_bytes(data)
    item = Background(store_id=who["store_id"], file_name=name, created_by=who["user_id"], **body.model_dump())
    db.add(item)
    db.commit()
    return _background_json(item)


@router.post("/backgrounds/{background_id}/approve")
def approve_background(background_id: int, style: Style | None = None, who=Depends(identity.require_owner),
                       db: Session = Depends(session)):
    """Use a saved frame for a theme: its own, or the one given."""
    item = _background(db, who, background_id)
    style = style or item.style
    rows = db.scalars(select(Background).where(Background.store_id == who["store_id"], Background.style == style,
                                               Background.format == item.format)).all()
    chosen = next((r for r in rows if r.file_name == item.file_name), None)
    if not chosen:  # first use on this theme; the picture itself is shared, not copied
        chosen = Background(store_id=who["store_id"], style=style, format=item.format,
                            file_name=item.file_name, created_by=who["user_id"])
        db.add(chosen)
    for other in rows:
        other.approved = False
    chosen.approved = True
    db.commit()
    return _background_json(chosen)


@router.get("/backgrounds/{background_id}/image")
def background_image(background_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    return FileResponse(VAR_DIR / "backgrounds" / _background(db, who, background_id).file_name)
