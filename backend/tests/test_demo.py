import io

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from test_app import do_import
from test_telegram import chat, message  # noqa: F401  (chat is a fixture)

from app.bot import demo, telegram
from app.db.core import Session
from app.db.models_core import Category, Order, Product, User
from app.marketing.providers import background as images
from app.shop import feedback, manage, service, stock, web

VISITOR = 999


def _texts(sent):
    return " ".join(data.get("text", "") for _, data in sent)


def test_strangers_are_refused_until_the_poster_demo_is_opened(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.delenv("TELEGRAM_OPEN_POSTER", raising=False)
    message("sugar 1kg 50", person=VISITOR)
    assert "not open to you" in _texts(chat)


def test_a_visitor_works_in_a_store_of_their_own(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OPEN_POSTER", "true")
    real = owner.get("/api/products?search=sugar").json()
    message("/start", person=VISITOR)
    assert "these 20 items and Kerala items" in _texts(chat) and "SUGAR" in _texts(chat)
    message("sugar 1kg 41", person=VISITOR)
    message("yes", person=VISITOR)
    assert [m for m, _ in chat][-2:] == ["sendPhoto", "sendSticker"]
    assert owner.get("/api/offers").json() == []  # the real store has no new offer
    assert owner.get("/api/products?search=sugar").json() == real  # nor a new price
    chat.clear()
    monkeypatch.setenv("SHOP_PUBLIC_URL", "https://shop.example")
    message("manage", person=VISITOR)  # their own demo shop, never the real one
    button = chat[-1][1]["reply_markup"]["inline_keyboard"][0][0]
    with Session() as db:
        mine = db.scalar(select(User.store_id).where(User.email == f"tg-{VISITOR}{demo.DOMAIN}"))
    assert manage._read(button["web_app"]["url"].rsplit("/", 1)[1])[0] == mine
    message("unicorn soap 1kg 10", person=VISITOR)
    assert "This is a demo" in _texts(chat)


def test_a_visitor_can_only_make_a_few_backgrounds_a_day(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OPEN_POSTER", "true")
    picture = io.BytesIO()
    Image.new("RGB", (90, 160), "green").save(picture, "PNG")
    made = []
    monkeypatch.setattr(images, "generate", lambda body: made.append(1) or (picture.getvalue(), "png"))
    monkeypatch.setattr(demo, "PER_VISITOR", 1)
    for _ in range(2):
        message("sugar 1kg 41, christmas design with snow", person=VISITOR)
        message("yes", person=VISITOR)
    assert len(made) == 1  # the second one is refused


def test_a_visitor_orders_from_their_own_shop_and_manages_it(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("TELEGRAM_OPEN_POSTER", "true")
    monkeypatch.setenv("TELEGRAM_OPEN_SHOP", "true")
    alerts = []
    monkeypatch.setattr(feedback, "tell", lambda to, text, store_id=0: alerts.append(to))
    monkeypatch.setattr(telegram, "_bot", "shop")
    message("sugar 1kg", person=VISITOR)
    with Session() as db:
        real = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
        mine = db.scalar(select(User.store_id).where(User.email == f"tg-{VISITOR}{demo.DOMAIN}"))
        assert mine and mine != real
        product = db.scalar(select(Product).where(Product.store_id == mine, Product.name == "SUGAR"))
        for said in (f"p:{product.id}", "1", "place", "Asha", "9876543210", "confirm"):
            service.handle(db, mine, f"tg-{VISITOR}", said)
        assert [o.store_id for o in db.scalars(select(Order))] == [mine]
    assert alerts == [VISITOR]  # the visitor is told, not the store's owner

    # Their own page opens for them alone.
    monkeypatch.setattr(web, "_telegram_says", lambda data, customer, bot="": data == customer)
    if not any(getattr(r, "path", "").startswith("/o/") for r in web.app.routes):
        web.app.include_router(manage.router)
    pages = TestClient(web.app, base_url="https://testserver")
    page = f"/o/{manage.token(mine, f'tg-{VISITOR}')}"
    me = {"x-telegram-data": f"tg-{VISITOR}"}
    start = pages.get(f"{page}/start", headers=me)
    assert start.json()["demo"] is True and start.json()["categories"] is not None
    assert len(pages.get(f"{page}/orders", headers=me).json()["waiting"]) == 1
    for someone_else in (real, mine + 999):
        other = f"/o/{manage.token(someone_else, f'tg-{VISITOR}')}"
        assert pages.get(f"{other}/start", headers=me).status_code == 401
    picture = {"file": ("x.png", b"x", "image/png")}
    assert pages.post(f"{page}/products/{product.id}/photo", files=picture, headers=me).status_code == 403


def test_nobody_has_to_type_manage(owner, chat, monkeypatch):  # noqa: F811
    do_import(owner)
    monkeypatch.setenv("SHOP_PUBLIC_URL", "https://shop.example")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test")
    feedback.tell(111, "New order #1", 1)
    button = chat[-1][1]["reply_markup"]["inline_keyboard"][0][0]
    assert button["text"] == "Manage store" and button["web_app"]["url"].startswith("https://shop.example/o/")
    chat.clear()
    message("/start manage")  # the button under a shop order
    assert chat[-1][1]["reply_markup"]["inline_keyboard"][0][0]["text"] == "Manage store"


def test_the_speciality_category_is_on_sale_beyond_the_limit(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("SHOP_ITEMS_LIMIT", "1")
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
        first = db.scalars(select(Product).where(*stock.on_sale(store))).all()
        other = db.scalar(select(Product).where(Product.store_id == store, Product.is_active, Product.mrp > 0,
                                                Product.id != first[0].id))
        other.category = Category(store_id=store, name=stock.SPECIAL)
        db.commit()
        assert {p.id for p in db.scalars(select(Product).where(*stock.on_sale(store)))} == {first[0].id, other.id}
