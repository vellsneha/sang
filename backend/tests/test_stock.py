from sqlalchemy import select
from test_app import do_import

from app.db.core import Session
from app.db.models_core import Product, User
from app.shop import service, stock


def test_a_demo_shop_offers_only_the_top_items(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setenv("SHOP_ITEMS_LIMIT", "1")
    with Session() as db:
        store = db.scalar(select(User.store_id).where(User.email == "owner@t.local"))
        shown = list(db.scalars(select(Product).where(*stock.on_sale(store))))
        assert len(shown) == 1
        hidden = db.scalar(select(Product).where(Product.store_id == store, Product.is_active,
                                                 Product.id != shown[0].id))
        assert stock.sold(db, store, shown[0].id) and not stock.sold(db, store, hidden.id)
        assert service.search(db, store, hidden.name) == []
        # A button naming a hidden item does not order it.
        service.handle(db, store, "tg-5", f"p:{hidden.id}")
        assert "only the top 1 items" in service.handle(db, store, "tg-5", "hi")[0]["text"]
        assert not service._chats[(store, "tg-5")]["cart"]
    monkeypatch.delenv("SHOP_ITEMS_LIMIT")
    assert stock.limit() == 0
