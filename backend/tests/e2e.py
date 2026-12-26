"""Owner workflow in a real browser, on the TEST database with made-up data.

    .venv/bin/python tests/e2e.py        (needs `pnpm build` in frontend/ first)
"""

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import conftest  # noqa: E402,F401  points this process at sang_test
from test_app import CSV  # noqa: E402

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.cli import create_user  # noqa: E402
from app.db.core import engine  # noqa: E402

assert engine.url.database == "sang_test"
with engine.begin() as connection:
    connection.execute(text("DROP SCHEMA IF EXISTS core CASCADE"))
    connection.execute(text("DROP SCHEMA IF EXISTS marketing CASCADE"))
command.upgrade(Config(str(HERE.parent / "alembic.ini")), "head")
os.environ["NEW_USER_PASSWORD"] = "test-password-123"
create_user("owner@t.local", "Owner", "owner")

shots = Path(os.environ.get("E2E_SHOTS", tempfile.mkdtemp()))
var = tempfile.mkdtemp()
env = {**os.environ, "SANG_VAR_DIR": var, "API_URL": "http://127.0.0.1:8199", "NEXT_TELEMETRY_DISABLED": "1",
       "GEMINI_API_KEY": "", "SARVAM_API_KEY": ""}
(Path(var) / "catalogue.csv").write_text(CSV)
frontend = HERE.parents[1] / "frontend"
# The API address is fixed at build time, so build into the normal folder with the test port.
subprocess.run(["pnpm", "build"], cwd=frontend, env=env, check=True, capture_output=True)
servers = [
    subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8199"], cwd=HERE.parent, env=env),
    subprocess.Popen(["node_modules/.bin/next", "start", "-p", "3199"], cwd=frontend, env=env),
]
try:
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:3199/login")
            break
        except OSError:
            time.sleep(0.5)
    with sync_playwright() as pw:
        page = pw.chromium.launch(channel="chrome").new_page(viewport={"width": 390, "height": 844})
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.goto("http://127.0.0.1:3199/login")
        page.wait_for_load_state("networkidle")
        page.get_by_label("Email").fill("owner@t.local")
        page.get_by_label("Password").fill("test-password-123")
        page.get_by_role("button", name="Log in").click()
        expect(page.get_by_role("heading", name="Overview")).to_be_visible()

        page.get_by_role("link", name="Imports").click()
        page.locator("input[type=file]").set_input_files(str(Path(var) / "catalogue.csv"))
        page.get_by_role("button", name="Import 2 rows").click()
        expect(page.get_by_role("status")).to_contain_text("Added 2")

        page.get_by_role("link", name="Products").click()
        page.get_by_role("button", name="TOOR DAL").click()
        page.get_by_label("Our price").fill("132")
        page.get_by_label("I checked the MRP").check()
        page.get_by_label("It is in stock").check()
        page.get_by_role("button", name="Approve price").click()
        expect(page.get_by_role("status")).to_contain_text("Price approved")

        page.get_by_role("link", name="Marketing Studio").click()
        page.get_by_label("Campaign name").fill("Test week")
        page.get_by_label("TOOR DAL").check()
        page.get_by_role("button", name="Create campaign").click()
        page.get_by_role("button", name="Generate posters").click()
        expect(page.get_by_alt_text("Square post poster preview")).to_be_visible(timeout=60000)
        page.get_by_role("button", name="Approve campaign").click()
        with page.expect_download() as download:
            page.get_by_role("link", name="Download").first.click()
        download.value.save_as(shots / "poster.png")
        page.get_by_role("button", name="+ Group").click()
        expect(page.get_by_text("· Group")).to_be_visible()
        page.screenshot(path=str(shots / "campaign-phone.png"), full_page=True)
        page.get_by_role("link", name="Test chat").click()
        for words in ("sugar 1kg 50, sankranti", "yes"):
            page.get_by_label("Message").fill(words)
            page.get_by_role("button", name="Send").click()
        expect(page.get_by_alt_text("Sticker")).to_be_visible(timeout=60000)
        page.screenshot(path=str(shots / "chat-phone.png"), full_page=True)
        page.get_by_role("button", name="Shop (customer)").click()
        for words in ("sugar", "2", "place", "Ravi"):
            page.get_by_label("Message").fill(words)
            page.get_by_role("button", name="Send").click()
            expect(page.get_by_text("Working…")).to_have_count(0)
        page.get_by_role("button", name="Yes, order").click()
        expect(page.get_by_text("has reached the store")).to_be_visible()
        page.get_by_role("link", name="Orders").click()
        page.get_by_role("button", name="Accept").click()
        expect(page.get_by_role("button", name="Ready for pickup")).to_be_visible()
        assert not problems, problems
    print("E2E passed. Screenshots in", shots)
finally:
    for server in servers:
        server.terminate()
        server.wait()
    subprocess.run(["pnpm", "build"], cwd=frontend, check=True, capture_output=True,
                   env={**os.environ, "NEXT_TELEMETRY_DISABLED": "1", "API_URL": "http://127.0.0.1:8100"})
