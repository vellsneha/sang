from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, String, UniqueConstraint, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

MONEY = Numeric(12, 2)
QTY = Numeric(14, 3)


class Store(Base):
    __tablename__ = "stores"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"))
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(default=True)


class LoginSession(Base):
    __tablename__ = "sessions"
    __table_args__ = {"schema": "core"}
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("core.users.id"))
    csrf_token: Mapped[str]
    expires_at: Mapped[datetime]


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("store_id", "name"), {"schema": "core"})
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"))
    name: Mapped[str]
    pricing_group: Mapped[str | None] = mapped_column(String(1))


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("store_id", "sku"), {"schema": "core"})
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"))
    sku: Mapped[str]
    name: Mapped[str]
    brand: Mapped[str] = mapped_column(default="")
    category_id: Mapped[int | None] = mapped_column(ForeignKey("core.categories.id"))
    pack_size: Mapped[str] = mapped_column(default="")
    sold_by: Mapped[str] = mapped_column(default="piece")
    mrp: Mapped[Decimal] = mapped_column(MONEY)
    current_selling_price: Mapped[Decimal | None] = mapped_column(MONEY)
    suggested_price: Mapped[Decimal | None] = mapped_column(MONEY)
    estimated_qty_sold: Mapped[Decimal | None] = mapped_column(QTY)
    sales_rank: Mapped[int | None] = mapped_column(index=True)
    needs_check: Mapped[str] = mapped_column(default="")
    image_file: Mapped[str | None]
    is_active: Mapped[bool] = mapped_column(default=True)
    deleted_at: Mapped[datetime | None]  # deleted by the owner; never active again
    owner_edited: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    category: Mapped[Category | None] = relationship(lazy="joined")


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("core.products.id"), index=True)
    previous_price: Mapped[Decimal | None] = mapped_column(MONEY)
    new_price: Mapped[Decimal] = mapped_column(MONEY)
    changed_by: Mapped[int] = mapped_column(ForeignKey("core.users.id"))
    changed_at: Mapped[datetime] = mapped_column(server_default=func.now())
    pos_confirmed_at: Mapped[datetime | None]


class Import(Base):
    __tablename__ = "imports"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"))
    source_filename: Mapped[str]
    file_sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(default="previewed")
    total_rows: Mapped[int]
    successful_rows: Mapped[int] = mapped_column(default=0)
    failed_rows: Mapped[int]
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None]
    action: Mapped[str]
    entity_type: Mapped[str]
    entity_id: Mapped[str]
    at: Mapped[datetime] = mapped_column(server_default=func.now())


class Customer(Base):
    """One person as one store knows them: who they are and what they prefer."""

    __tablename__ = "customers"
    __table_args__ = (UniqueConstraint("store_id", "contact"), {"schema": "core"})
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"), index=True)
    contact: Mapped[str]  # phone number; test-N in the test chat
    name: Mapped[str] = mapped_column(default="")
    phone: Mapped[str] = mapped_column(String(10), default="", server_default="")
    language: Mapped[str] = mapped_column(String(3), default="en")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Order(Base):
    """A pickup order. Holds customer details, so it stays in the core schema."""

    __tablename__ = "orders"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"), index=True)
    customer_id: Mapped[int | None] = mapped_column(index=True)
    customer: Mapped[str]
    customer_name: Mapped[str]
    customer_phone: Mapped[str] = mapped_column(String(10), default="", server_default="")
    status: Mapped[str] = mapped_column(String(10), default="new")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    lines: Mapped[list["OrderLine"]] = relationship(lazy="selectin", order_by="OrderLine.id")


class OrderLine(Base):
    __tablename__ = "order_lines"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("core.orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("core.products.id"))
    name: Mapped[str]
    qty: Mapped[Decimal] = mapped_column(QTY)
    unit: Mapped[str]
    unit_price: Mapped[Decimal | None] = mapped_column(MONEY)
    mrp: Mapped[Decimal | None] = mapped_column(MONEY)  # when it was ordered
    added: Mapped[bool] = mapped_column(default=False, server_default=false())  # after the order was first sent
    missing: Mapped[bool] = mapped_column(default=False, server_default=false())  # the customer has to answer


class Feedback(Base):
    """A complaint or suggestion from a customer. Personal, so it stays in the core schema."""

    __tablename__ = "feedback"
    __table_args__ = {"schema": "core"}
    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("core.stores.id"), index=True)
    customer: Mapped[str]
    customer_name: Mapped[str]
    message: Mapped[str] = mapped_column(String(1000))
    done: Mapped[bool] = mapped_column(default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
