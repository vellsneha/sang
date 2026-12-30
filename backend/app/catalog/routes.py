import hashlib
import json
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalog import cutout, importer
from app.core import identity
from app.core.config import MAX_UPLOAD_BYTES, VAR_DIR
from app.db.core import session
from app.db.models_core import AuditLog, Category, Import, Product

router = APIRouter(prefix="/api")
IMAGE_TYPES = {b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpg"}


def audit(db: Session, who: dict, action: str, entity: str, entity_id) -> None:
    db.add(AuditLog(user_id=who["user_id"], action=action, entity_type=entity, entity_id=str(entity_id)))


def product_json(p: Product) -> dict:

    def text(value):
        return None if value is None else str(value)

    return {
        "id": p.id, "sku": p.sku, "name": p.name, "brand": p.brand, "pack_size": p.pack_size,
        "sold_by": p.sold_by, "category_id": p.category_id,
        "category": p.category.name if p.category else None,
        "pricing_group": p.category.pricing_group if p.category else None,
        "mrp": text(p.mrp), "current_selling_price": text(p.current_selling_price),
        "suggested_price": text(p.suggested_price), "estimated_qty_sold": text(p.estimated_qty_sold),
        "sales_rank": p.sales_rank, "needs_check": p.needs_check, "has_image": bool(p.image_file),
        "is_active": p.is_active,
    }


def get_product(db: Session, who: dict, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if not product or product.store_id != who["store_id"]:
        raise HTTPException(404, "Product not found")
    return product


@router.get("/categories")
def categories(who=Depends(identity.current), db: Session = Depends(session)):
    rows = db.scalars(select(Category).where(Category.store_id == who["store_id"]).order_by(Category.name))
    return [{"id": c.id, "name": c.name, "pricing_group": c.pricing_group} for c in rows]


class CategoryBody(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    pricing_group: str | None = Field(None, pattern="^[ABC]$")


@router.post("/categories", status_code=201)
def add_category(body: CategoryBody, who=Depends(identity.require_owner), db: Session = Depends(session)):
    if db.scalar(select(Category).where(Category.store_id == who["store_id"], Category.name == body.name)):
        raise HTTPException(409, "That category already exists")
    category = Category(store_id=who["store_id"], **body.model_dump())
    db.add(category)
    db.flush()
    audit(db, who, "category.create", "category", category.id)
    db.commit()
    return {"id": category.id, **body.model_dump()}


@router.patch("/categories/{category_id}")
def edit_category(category_id: int, body: CategoryBody, who=Depends(identity.require_owner),
                  db: Session = Depends(session)):
    category = db.get(Category, category_id)
    if not category or category.store_id != who["store_id"]:
        raise HTTPException(404, "Category not found")
    category.name, category.pricing_group = body.name, body.pricing_group
    audit(db, who, "category.update", "category", category.id)
    db.commit()
    return {"id": category.id, **body.model_dump()}


@router.get("/products")
def products(q: str = "", category_id: int | None = None, page: int = 1, size: int = 50,
             who=Depends(identity.current), db: Session = Depends(session)):
    size, page = max(1, min(size, 100)), max(page, 1)
    where = [Product.store_id == who["store_id"], Product.deleted_at.is_(None)]
    if q:
        where.append(Product.name.icontains(q, autoescape=True))
    if category_id:
        where.append(Product.category_id == category_id)
    total = db.scalar(select(func.count(Product.id)).where(*where))
    rows = db.scalars(select(Product).where(*where)
                      .order_by(Product.sales_rank.asc().nulls_last(), Product.name, Product.id)
                      .offset((page - 1) * size).limit(size))
    return {"total": total, "page": page, "size": size, "items": [product_json(p) for p in rows]}


@router.get("/products/{product_id}")
def product(product_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    return product_json(get_product(db, who, product_id))


class ProductBody(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    brand: str = Field("", max_length=40)
    pack_size: str = Field("", max_length=20)
    sold_by: str = Field("piece", pattern="^(piece|weight)$")
    category_id: int | None = None
    mrp: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


def _check_category(db, who, category_id):
    if category_id:
        category = db.get(Category, category_id)
        if not category or category.store_id != who["store_id"]:
            raise HTTPException(422, "Unknown category")


@router.post("/products", status_code=201)
def add_product(body: ProductBody, who=Depends(identity.current), db: Session = Depends(session)):
    _check_category(db, who, body.category_id)
    product = Product(store_id=who["store_id"], sku=f"M-{uuid.uuid4().hex[:10]}", owner_edited=True,
                      **body.model_dump())
    db.add(product)
    db.flush()
    audit(db, who, "product.create", "product", product.id)
    db.commit()
    db.refresh(product)
    return product_json(product)


@router.patch("/products/{product_id}")
def edit_product(product_id: int, body: ProductBody, who=Depends(identity.current),
                 db: Session = Depends(session)):
    product = get_product(db, who, product_id)
    _check_category(db, who, body.category_id)
    for key, value in body.model_dump().items():
        setattr(product, key, value)
    product.owner_edited, product.needs_check = True, ""
    audit(db, who, "product.update", "product", product.id)
    db.commit()
    db.refresh(product)
    return product_json(product)


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 10 MB")
    return data


@router.post("/products/{product_id}/image")
async def upload_image(product_id: int, file: UploadFile, remove_background: bool = False,
                       who=Depends(identity.current), db: Session = Depends(session)):
    product = get_product(db, who, product_id)
    data = await read_upload(file)
    kind = next((ext for magic, ext in IMAGE_TYPES.items() if data.startswith(magic)), None)
    if not kind:
        raise HTTPException(422, "Upload a PNG or JPEG photo")
    if remove_background:
        if not cutout.available():
            raise HTTPException(503, "The background-removal model is not installed. Untick the box to upload as is.")
        try:
            data, kind = await run_in_threadpool(cutout.remove_background, data), "png"
        except Exception:
            raise HTTPException(422, "Could not remove the background. Untick the box to upload as is.") from None
    folder = VAR_DIR / "images"
    folder.mkdir(parents=True, exist_ok=True)
    product.image_file = f"{uuid.uuid4().hex}.{kind}"
    (folder / product.image_file).write_bytes(data)
    audit(db, who, "product.image", "product", product.id)
    db.commit()
    return {"ok": True}


@router.get("/products/{product_id}/image")
def image(product_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    product = get_product(db, who, product_id)
    if not product.image_file:
        raise HTTPException(404, "No photo")
    return FileResponse(VAR_DIR / "images" / product.image_file)


def _staged(import_id: int):
    return VAR_DIR / "imports" / f"{import_id}.json"


@router.get("/imports")
def imports(who=Depends(identity.current), db: Session = Depends(session)):
    rows = db.scalars(select(Import).where(Import.store_id == who["store_id"]).order_by(Import.id.desc()).limit(50))
    return [{"id": i.id, "filename": i.source_filename, "status": i.status, "total": i.total_rows,
             "successful": i.successful_rows, "failed": i.failed_rows, "summary": i.summary,
             "created_at": i.created_at.isoformat()} for i in rows]


@router.post("/imports/upload")
async def upload(file: UploadFile, who=Depends(identity.current), db: Session = Depends(session)):
    """Validate and preview. Nothing changes until confirm."""
    data = await read_upload(file)
    try:
        headers, rows = importer.read_table(file.filename or "", data)
        mapping = importer.suggest_mapping(headers)
        good, bad = importer.parse(headers, rows, mapping)
    except Exception as error:
        message = str(error) if isinstance(error, ValueError) else "Could not read this file"
        raise HTTPException(422, message) from None
    digest = hashlib.sha256(data).hexdigest()
    seen = db.scalar(select(Import.id).where(Import.store_id == who["store_id"], Import.file_sha256 == digest,
                                             Import.status == "confirmed").limit(1))
    record = Import(store_id=who["store_id"], source_filename=(file.filename or "")[:200], file_sha256=digest,
                    total_rows=len(rows), failed_rows=len(bad), summary={"errors": bad[:50]})
    db.add(record)
    db.commit()
    _staged(record.id).parent.mkdir(parents=True, exist_ok=True)
    _staged(record.id).write_text(json.dumps(good, default=str))
    return {"id": record.id, "total": len(rows), "valid": len(good), "failed": len(bad), "errors": bad[:50],
            "mapping": mapping, "already_imported": bool(seen),
            "preview": json.loads(json.dumps(good[:10], default=str))}


@router.post("/imports/{import_id}/confirm")
def confirm(import_id: int, who=Depends(identity.current), db: Session = Depends(session)):
    record = db.get(Import, import_id, with_for_update=True)
    if not record or record.store_id != who["store_id"]:
        raise HTTPException(404, "Import not found")
    if record.status != "previewed" or not _staged(import_id).exists():
        raise HTTPException(409, "This import was already processed")
    items = json.loads(_staged(import_id).read_text())
    for item in items:
        for key in ("mrp", "suggested_price", "estimated_qty_sold"):
            item[key] = None if item[key] is None else Decimal(item[key])
    counts = importer.apply(db, who["store_id"], items)
    record.status, record.successful_rows = "confirmed", len(items)
    record.summary = {**record.summary, **counts}
    audit(db, who, "import.confirm", "import", record.id)
    db.commit()
    _staged(import_id).unlink()
    return counts
