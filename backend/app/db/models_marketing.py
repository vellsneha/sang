"""Publishable data only. No cost, margin or sales figures belong here."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

MONEY = Numeric(12, 2)


class Offer(Base):
    __tablename__ = "publishable_offers"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(index=True)
    product_ref: Mapped[int] = mapped_column(index=True)
    store_name: Mapped[str] = mapped_column(default="", server_default="")
    product_name: Mapped[str]
    brand: Mapped[str]
    pack_size: Mapped[str]
    sold_by: Mapped[str]
    selling_price: Mapped[Decimal] = mapped_column(MONEY)
    mrp: Mapped[Decimal] = mapped_column(MONEY)
    image_file: Mapped[str | None]
    valid_from: Mapped[date]
    valid_until: Mapped[date]
    approved_by: Mapped[int]
    approved_at: Mapped[datetime] = mapped_column(server_default=func.now())
    revoked_at: Mapped[datetime | None]


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(index=True)
    name: Mapped[str]
    objective: Mapped[str]
    language: Mapped[str]
    style: Mapped[str]
    headline: Mapped[str]
    body: Mapped[str]
    terms: Mapped[str]
    offer_ids: Mapped[list[int]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="draft")
    created_by: Mapped[int]
    approved_by: Mapped[int | None]
    approved_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Asset(Base):
    __tablename__ = "campaign_assets"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("marketing.campaigns.id", ondelete="CASCADE"), index=True)
    format: Mapped[str]
    file_name: Mapped[str]
    provider: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Background(Base):
    __tablename__ = "backgrounds"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(index=True)
    style: Mapped[str]
    format: Mapped[str]
    file_name: Mapped[str]
    approved: Mapped[bool] = mapped_column(default=False)
    created_by: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class OutboundRequest(Base):
    """The exact data sent to an external service."""

    __tablename__ = "outbound_requests"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(index=True)
    provider: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSON)
    sent_by: Mapped[int]
    sent_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Share(Base):
    __tablename__ = "campaign_shares"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("marketing.campaigns.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str]
    recorded_by: Mapped[int]
    at: Mapped[datetime] = mapped_column(server_default=func.now())


class Event(Base):
    __tablename__ = "events"
    __table_args__ = {"schema": "marketing"}
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    action: Mapped[str]
    campaign_id: Mapped[int]
    at: Mapped[datetime] = mapped_column(server_default=func.now())
