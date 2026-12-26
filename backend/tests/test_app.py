import ast
import base64
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from conftest import login
from PIL import Image, ImageDraw
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import ProgrammingError

from app.catalog import cutout
from app.db.marketing import Session
from app.db.marketing import engine as marketing_engine
from app.db.models_marketing import Asset
from app.marketing import render
from app.marketing.frame import content_box
from app.marketing.providers import background as ai
from app.marketing.providers.background import BackgroundRequest

CSV = ("product_id,product_name,brand,category,pack_size,"
       "sold_by,mrp,our_price,estimated_qty_sold,sales_rank,pricing_group\n"
       "100,TOOR DAL,,Pulses and lentils,1 kg,weight,145.00,,987654.00,1,A\n"
       "101,SUGAR,,Sugar and salt,1 kg,weight,60.00,,10,2,A\n")


def do_import(client, content=CSV, name="catalogue.csv"):
    preview = client.post("/api/imports/upload", files={"file": (name, content.encode())})
    assert preview.status_code == 200, preview.text
    result = client.post(f"/api/imports/{preview.json()['id']}/confirm")
    assert result.status_code == 200, result.text
    return preview.json(), result.json()


def first_product(client):
    return client.get("/api/products").json()["items"][0]


def approval(product_id, price="140", **extra):
    return {"product_id": product_id, "selling_price": price, "valid_from": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=7)).isoformat(), "mrp_checked": True,
            "in_stock": True, **extra}


def campaign_body(offer_id, **extra):
    return {"name": "Week 1", "objective": "weekly_savings", "language": "en", "style": "clean",
            "offer_ids": [offer_id], **extra}


def make_offer(owner):
    do_import(owner)
    response = owner.post("/api/offers", json=approval(first_product(owner)["id"]))
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --- imports ---

def test_same_file_twice_changes_nothing(owner):
    assert do_import(owner)[1] == {"created": 2, "updated": 0, "unchanged": 0}
    preview, result = do_import(owner)
    assert preview["already_imported"]
    assert result == {"created": 0, "updated": 0, "unchanged": 2}
    assert owner.get("/api/products").json()["total"] == 2


def test_bad_rows_are_reported_and_skipped(owner):
    content = ("sku,name,mrp,our_price\n1,GOOD,10,\n1,REPEAT,10,\n2,,10,\n3,NAN PRICE,abc,\n"
               "4,ZERO,0,\n5,ABOVE MRP,10,11\n6,NEGATIVE,-1,\n")
    preview, result = do_import(owner, content)
    assert (preview["valid"], preview["failed"], result["created"]) == (1, 6, 1)


def test_missing_column_and_wrong_type_are_refused(owner):
    for name, content in (("a.csv", b"name,mrp\nX,1\n"), ("a.pdf", b"x"), ("a.xlsx", b"not a workbook")):
        assert owner.post("/api/imports/upload", files={"file": (name, content)}).status_code == 422


def test_owner_edits_survive_reimport(owner):
    do_import(owner)
    product = first_product(owner)
    kept = ("brand", "pack_size", "sold_by", "category_id", "mrp")
    body = {k: product[k] for k in kept} | {"name": "Toor Dal Premium"}
    assert owner.patch(f"/api/products/{product['id']}", json=body).status_code == 200
    do_import(owner)
    assert first_product(owner)["name"] == "Toor Dal Premium"


# --- approval ---

def test_only_owner_approves_and_never_above_mrp(owner, staff):
    do_import(owner)
    pid = first_product(owner)["id"]
    assert staff.post("/api/offers", json=approval(pid)).status_code == 403
    assert owner.post("/api/offers", json=approval(pid, "146")).status_code == 422
    assert owner.post("/api/offers", json=approval(pid, in_stock=False)).status_code == 422
    assert owner.get("/api/offers").json() == []


def test_approved_price_is_listed_for_the_till(owner):
    make_offer(owner)
    changes = owner.get("/api/price-changes").json()
    assert changes[0]["new_price"] == "140.00"
    owner.post(f"/api/price-changes/{changes[0]['id']}/pos-confirmed")
    assert owner.get("/api/price-changes").json() == []


# --- campaigns ---

def test_campaign_needs_posters_and_owner_approval(owner, staff):
    offer = make_offer(owner)
    cid = staff.post("/api/campaigns", json=campaign_body(offer)).json()["id"]
    assert owner.post(f"/api/campaigns/{cid}/approve").status_code == 409  # no posters yet
    made = staff.post(f"/api/campaigns/{cid}/generate-creative")
    assert made.status_code == 200, made.text
    assets = made.json()["assets"]
    assert {a["format"] for a in assets} == set(render.SIZES)
    url = f"/api/campaigns/{cid}/assets/{assets[0]['id']}"
    assert staff.get(url).content.startswith(b"\x89PNG")
    assert staff.get(url + "?download=true").status_code == 409
    assert staff.post(f"/api/campaigns/{cid}/shares", json={"channel": "other"}).status_code == 409
    assert staff.post(f"/api/campaigns/{cid}/approve").status_code == 403
    assert owner.post(f"/api/campaigns/{cid}/approve").json()["status"] == "approved"
    assert staff.get(url + "?download=true").status_code == 200
    # Withdrawing the price blocks further sharing.
    owner.post(f"/api/offers/{offer}/revoke")
    assert staff.get(url + "?download=true").status_code == 409


def test_editing_resets_approval(owner):
    offer = make_offer(owner)
    cid = owner.post("/api/campaigns", json=campaign_body(offer)).json()["id"]
    owner.post(f"/api/campaigns/{cid}/generate-creative")
    owner.post(f"/api/campaigns/{cid}/approve")
    edited = owner.put(f"/api/campaigns/{cid}", json=campaign_body(offer, headline="New")).json()
    assert (edited["status"], edited["assets"]) == ("draft", [])


def test_prices_cannot_be_typed_into_wording(owner):
    offer = make_offer(owner)
    assert owner.post("/api/campaigns", json=campaign_body(offer, headline="Only ₹1")).status_code == 422


@pytest.mark.parametrize("language", ["en", "te", "hi"])
def test_languages_have_wording(owner, language):
    offer = make_offer(owner)
    made = owner.post("/api/campaigns", json=campaign_body(offer, language=language)).json()
    assert made["headline"] and made["body"] and made["terms"]


def test_poster_text_is_escaped(owner):
    from app.db.models_marketing import Campaign, Offer
    offer = make_offer(owner)
    cid = owner.post("/api/campaigns", json=campaign_body(offer, headline="<img src=x>")).json()["id"]
    with Session() as db:
        html = render.build_html(db.get(Campaign, cid), [db.get(Offer, offer)], "square")
    assert "<img src=x>" not in html and "&lt;img" in html and "₹140" in html


# --- privacy and access ---

def test_marketing_role_cannot_read_internal_tables():
    for table in ("products", "price_history", "users", "imports"):
        with pytest.raises(ProgrammingError, match="permission denied"), marketing_engine.connect() as c:
            c.execute(text(f"SELECT * FROM core.{table}"))


def test_marketing_role_cannot_create_or_change_offers():
    with pytest.raises(ProgrammingError, match="permission denied"), marketing_engine.connect() as c:
        c.execute(text("UPDATE marketing.publishable_offers SET selling_price = 1"))


def test_marketing_code_does_not_import_internal_modules():
    allowed = ("app.core", "app.db.marketing", "app.db.models_marketing", "app.marketing")
    for path in (Path(__file__).parents[1] / "app" / "marketing").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [f"{node.module}.{a.name}" for a in node.names] if isinstance(node, ast.ImportFrom) else [])
            for name in names:
                if name.startswith("app."):
                    assert name.startswith(allowed), f"{path.name} imports {name}"


def test_marketing_responses_never_carry_sales_figures(owner):
    offer = make_offer(owner)  # the product has the canary quantity 987654
    responses = [owner.get("/api/offers"), owner.post("/api/campaigns", json=campaign_body(offer))]
    for response in responses:
        assert "987654" not in response.text and "estimated" not in response.text


def test_provider_request_accepts_only_fixed_choices():
    good = {"style": "clean", "format": "square"}
    assert set(BackgroundRequest(**good).model_dump()) == set(good)
    for bad in ({**good, "selling_price": "1"}, {**good, "style": "anything I type"}):
        with pytest.raises(ValidationError):
            BackgroundRequest(**bad)


def test_other_store_sees_nothing(owner, other):
    offer = make_offer(owner)
    pid = first_product(owner)["id"]
    cid = owner.post("/api/campaigns", json=campaign_body(offer)).json()["id"]
    assert other.get("/api/products").json()["total"] == 0
    assert other.get(f"/api/products/{pid}").status_code == 404
    assert other.get(f"/api/campaigns/{cid}").status_code == 404
    assert other.get("/api/offers").json() == []
    assert other.post("/api/campaigns", json=campaign_body(offer)).status_code == 409


def test_login_csrf_and_lockout(owner):
    from fastapi.testclient import TestClient

    from app.main import app
    anonymous = TestClient(app)
    for path in ("/api/products", "/api/offers", "/api/campaigns", "/api/imports"):
        assert anonymous.get(path).status_code == 401
    session = login("owner@t.local")
    del session.headers["x-csrf-token"]
    assert session.post("/api/categories", json={"name": "X"}).status_code == 403
    attempts = [anonymous.post("/api/auth/login", json={"email": "owner@t.local", "password": "no"}).status_code
                for _ in range(6)]
    assert attempts == [401] * 5 + [429]
    owner.post("/api/auth/logout")
    assert owner.get("/api/products").status_code == 401


# --- AI backgrounds (the provider is faked; tests never call out) ---

PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhWpXqwAAAABJRU5ErkJggg==")


@pytest.fixture
def fake_provider(monkeypatch):
    sent = []

    def generate(body):
        sent.append(body)
        return PIXEL, "png"

    monkeypatch.setattr(ai, "generate", generate)
    return sent


def test_only_fixed_theme_data_is_sent_out(owner, staff, fake_provider):
    make_offer(owner)
    body = {"style": "sankranti", "format": "status"}
    assert staff.post("/api/backgrounds", json=body).status_code == 403
    assert owner.post("/api/backgrounds", json={**body, "prompt": "TOOR DAL"}).status_code == 422
    assert owner.post("/api/backgrounds", json=body).status_code == 201
    assert fake_provider == [ai.payload(ai.BackgroundRequest(**body))]
    for secret in ("TOOR", "SUGAR", "987654", "145", "140", "Manikanta"):
        assert secret not in json.dumps(fake_provider)


def test_background_is_used_only_after_approval(owner, fake_provider):
    offer = make_offer(owner)
    made = owner.post("/api/backgrounds", json={"style": "sankranti", "format": "square"}).json()
    cid = owner.post("/api/campaigns", json=campaign_body(offer, style="sankranti")).json()["id"]

    def providers():
        owner.post(f"/api/campaigns/{cid}/generate-creative")
        with Session() as db:
            return {a.format: a.provider for a in db.scalars(select(Asset))}

    assert providers()["square"] == "built-in"
    owner.post(f"/api/backgrounds/{made['id']}/approve")
    assert providers() == {"status": "built-in", "square": ai.MODEL, "landscape": "built-in"}


def test_discount_is_never_rounded_up():
    assert render.percent_off(Decimal("210"), Decimal("185")) == 11  # 11.9%
    assert render.percent_off(Decimal("100"), Decimal("100")) == 0


def test_content_uses_the_empty_box_but_leaves_at_most_a_medium_border(tmp_path):
    def box(rectangle):
        image = Image.new("RGB", (768, 1376), "#cc5500")
        ImageDraw.Draw(image).rectangle(rectangle, fill="#fff5dc")
        image.save(tmp_path / f"{rectangle[0]}.png")
        return content_box(tmp_path / f"{rectangle[0]}.png", (1080, 1920))

    # A very wide decorated border is overlapped down to the margin.
    assert box((100, 300, 660, 1100)) == (97, 115, 886, 1690)
    # A box already wider than that is used as it is.
    left, top, width, height = box((20, 40, 748, 1336))
    assert left < 97 and top < 115 and width > 886 and height > 1690


def test_background_removal_is_optional(owner, monkeypatch):
    do_import(owner)
    url = f"/api/products/{first_product(owner)['id']}/image"
    monkeypatch.setattr(cutout, "available", lambda: True)
    monkeypatch.setattr(cutout, "remove_background", lambda data: PIXEL + b"cut")
    jpeg = {"file": ("p.jpg", b"\xff\xd8\xffxx")}
    owner.post(url, files=jpeg)
    assert owner.get(url).content == b"\xff\xd8\xffxx"
    owner.post(url + "?remove_background=true", files=jpeg)
    assert owner.get(url).content == PIXEL + b"cut"


def test_every_frame_is_kept_and_reusable_on_any_theme(owner, fake_provider):
    body = {"style": "sankranti", "format": "square"}
    first = owner.post("/api/backgrounds", json=body).json()
    owner.post("/api/backgrounds", json=body)
    saved = owner.get("/api/backgrounds?style=diwali").json()
    assert len(saved) == 2 and not any(b["approved"] for b in saved)
    for _ in range(2):  # choosing again must not pile up copies
        assert owner.post(f"/api/backgrounds/{first['id']}/approve?style=diwali").status_code == 200
    saved = owner.get("/api/backgrounds?style=diwali").json()
    assert [b["approved"] for b in saved] == [False, True]
    assert not any(b["approved"] for b in owner.get("/api/backgrounds?style=sankranti").json())
    assert len(fake_provider) == 2
