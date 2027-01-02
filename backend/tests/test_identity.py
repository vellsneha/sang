from test_app import do_import
from test_shop import say

from app.shop import service


def order(client, name=True):
    for words in ("sugar", "1", "place"):
        reply = say(client, words)
    if name:
        say(client, "Ravi")
        say(client, "9876543210")
    return reply, say(client, "confirm")


def test_a_customer_is_remembered_with_their_orders_and_language(owner):
    do_import(owner)
    service._chats.clear()
    order(owner)
    first = owner.get("/api/orders").json()[0]["id"]
    for status in ("accepted", "ready", "collected"):
        owner.post(f"/api/orders/{first}/status", json={"status": status})
    service._chats.clear()  # as after a restart
    assert "Welcome back, Ravi" in say(owner, "hi")["text"]
    reply, placed = order(owner, name=False)
    assert "under the name Ravi" in reply["text"] and "Order #2" in placed["text"]
    assert "Order #2" in say(owner, "my orders")["text"]
    assert "SUGAR" in say(owner, "reorder")["text"]
    say(owner, "tamil")
    service._chats.clear()
    say(owner, "cart")
    assert [c["language"] for c in service._chats.values()] == ["ta"]


def test_each_store_owner_and_customer_sees_only_their_own(owner, other):
    do_import(owner)
    service._chats.clear()
    order(owner)
    assert "no orders yet" in say(other, "my orders")["text"]
    assert other.get("/api/orders").json() == []
    assert other.get("/api/campaigns").json() == []
