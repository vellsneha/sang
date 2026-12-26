"""python -m app.cli create-user EMAIL NAME owner|staff   (password is prompted)
python -m app.cli create-store "STORE NAME" OWNER_EMAIL OWNER_NAME
python -m app.cli import FILE OWNER_EMAIL"""

import getpass
import os
import sys
from pathlib import Path

from sqlalchemy import select

from app.auth.service import hasher
from app.catalog import importer
from app.core.config import STORE_NAME
from app.db.core import Session
from app.db.models_core import AuditLog, Store, User


def create_user(email: str, name: str, role: str, store_name: str = "") -> None:
    if role not in ("owner", "staff"):
        sys.exit("role must be owner or staff")
    password = os.environ.get("NEW_USER_PASSWORD") or getpass.getpass("Password (10+ characters): ")
    if len(password) < 10:
        sys.exit("Password is too short")
    with Session() as db:
        store = None if store_name else db.scalar(select(Store).order_by(Store.id).limit(1))
        if not store:
            store = Store(name=store_name or STORE_NAME or "My Store")
            db.add(store)
            db.flush()
        if db.scalar(select(User).where(User.email == email.lower())):
            sys.exit("That user already exists")
        db.add(User(store_id=store.id, email=email.lower(), name=name, role=role,
                    password_hash=hasher.hash(password)))
        db.commit()
    print(f"Created {role} {email}")


def create_store(store_name: str, email: str, owner_name: str) -> None:
    """A new store with its own owner, products, posters and orders."""
    create_user(email, owner_name, "owner", store_name)


def import_file(path: str, email: str) -> None:
    with Session() as db:
        user = db.scalar(select(User).where(User.email == email.lower()))
        headers, rows = importer.read_table(path, Path(path).read_bytes())
        good, bad = importer.parse(headers, rows, importer.suggest_mapping(headers))
        counts = importer.apply(db, user.store_id, good)
        db.add(AuditLog(user_id=user.id, action="import.cli", entity_type="import", entity_id=Path(path).name))
        db.commit()
    print(counts, "failed rows:", len(bad), bad[:3])


if __name__ == "__main__":
    {"create-user": create_user, "create-store": create_store, "import": import_file}[sys.argv[1]](*sys.argv[2:])
