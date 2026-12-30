import os
import tempfile
from pathlib import Path

from app.core.config import ROOT  # loads .env

# Point everything at the throwaway database and folder before connections exist.
# A second run at the same time needs its own, named in SANG_TEST_DB.
TEST_DB = os.environ.get("SANG_TEST_DB", "sang_test")
assert TEST_DB.startswith("sang_test")
for name in ("CORE", "MARKETING"):
    os.environ[f"{name}_DATABASE_URL"] = os.environ[f"{name}_DATABASE_URL"].rsplit("/", 1)[0] + "/" + TEST_DB
_var = tempfile.TemporaryDirectory()

import app.core.config as config

config.VAR_DIR = Path(_var.name)

os.environ["GEMINI_API_KEY"] = os.environ["SARVAM_API_KEY"] = ""  # tests never call out
os.environ["TELEGRAM_OWNER_ID"] = ""  # nor message the real owner
os.environ["TELEGRAM_OPEN_SHOP"] = os.environ["TELEGRAM_OPEN_POSTER"] = ""  # a public demo's switches, off
os.environ["SHOP_ITEMS_LIMIT"] = os.environ["CHAT_LOG"] = ""
os.environ["TELEGRAM_BOT_TOKEN"] = os.environ["TELEGRAM_SHOP_BOT_TOKEN"] = os.environ["KAPSO_API_KEY"] = ""

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.auth.service import _failures, hasher
from app.bot import service as bot
from app.db.base import metadata
from app.db.core import Session, engine
from app.db.models_core import Store, User
from app.main import app
from app.shop import service as shop

assert engine.url.database == TEST_DB


@pytest.fixture(scope="session", autouse=True)
def schema():
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA IF EXISTS core CASCADE"))
        connection.execute(text("DROP SCHEMA IF EXISTS marketing CASCADE"))
    command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")


@pytest.fixture(autouse=True)
def clean():
    _failures.clear()
    shop._chats.clear()  # they point at records that are about to be wiped
    bot._chats.clear()
    bot._last.clear()
    bot._said.clear()
    with engine.begin() as connection:
        names = ", ".join(f"{t.schema}.{t.name}" for t in metadata.sorted_tables)
        connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    with Session() as db:
        for store in ("Test Store", "Other Store"):
            db.add(Store(name=store))
        db.flush()
        for store_id, email, role in ((1, "owner@t.local", "owner"), (1, "staff@t.local", "staff"),
                                      (2, "other@t.local", "owner")):
            db.add(User(store_id=store_id, email=email, name=role, role=role,
                        password_hash=hasher.hash("test-password-123")))
        db.commit()


def login(email: str) -> TestClient:
    client = TestClient(app)
    response = client.post("/api/auth/login", json={"email": email, "password": "test-password-123"})
    assert response.status_code == 200, response.text
    client.headers["x-csrf-token"] = response.json()["csrf_token"]
    return client


@pytest.fixture
def owner():
    return login("owner@t.local")


@pytest.fixture
def staff():
    return login("staff@t.local")


@pytest.fixture
def other():
    return login("other@t.local")
