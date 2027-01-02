
from test_app import approval, do_import, first_product

from app.shop import ai


def say(client, message):
    response = client.post("/api/shop/test-message", json={"text": message})
    assert response.status_code == 200, response.text
    return response.json()["replies"][0]


def test_search_order_and_accept(owner, staff):
    do_import(owner)
    reply = say(owner, "do you have sugar?")
    assert "How many" in reply["text"] and "confirmed by the store" in reply["text"]
    assert "Added SUGAR" in say(owner, "q:2")["text"]
    assert "price to be confirmed" in say(owner, "cart")["text"]
    assert "name" in say(owner, "place")["text"]
    say(owner, "Ravi")
    assert "not a 10-digit" in say(owner, "12345")["text"]
    assert "98765" in say(owner, "+91 98765 43210")["text"]
    assert owner.get("/api/orders").json() == []  # not until confirmed
    assert "Order #1" in say(owner, "confirm")["text"]
    order = staff.get("/api/orders").json()[0]
    assert (order["customer_name"], order["status"], order["complete"]) == ("Ravi", "new", False)
    assert staff.post("/api/orders/1/status", json={"status": "collected"}).status_code == 409
    assert staff.post("/api/orders/1/status", json={"status": "accepted"}).json()["status"] == "accepted"


def test_only_approved_prices_are_quoted(owner):
    do_import(owner)
    product = first_product(owner)
    owner.post("/api/offers", json=approval(product["id"], "140"))
    assert "₹140" in say(owner, product["name"])["text"]
    offer = owner.get("/api/offers").json()[0]
    owner.post(f"/api/offers/{offer['id']}/revoke")
    assert "confirmed by the store" in say(owner, product["name"])["text"]


def test_orders_stay_inside_their_store(owner, other):
    do_import(owner)
    for words in ("sugar", "1", "place", "Ravi", "9876543210", "confirm"):
        say(owner, words)
    assert other.get("/api/orders").json() == []
    assert other.post("/api/orders/1/status", json={"status": "accepted"}).status_code == 404


def test_nothing_personal_or_priced_is_sent_to_the_ai():
    sent = ai.scrub("send 2 kg sugar, ₹50 or 45 rupees, call +91 98765 43210, a@b.com my name is Ravi Kumar")
    assert sent == "send 2 kg sugar, or , call ,"
    body = str(ai.payload(ai.scrub("sugar rs 60")))
    assert "60" not in body.split("Message:")[1]


def test_ai_reading_adds_several_items(owner, monkeypatch):
    do_import(owner)
    meant = {"intent": "items", "quantity": 0, "reply": "", "items": [
        {"name": "sugar", "size": "1kg", "quantity": 2}, {"name": "toor dal", "size": "", "quantity": 1},
        {"name": "dragon fruit", "size": "", "quantity": 1}]}
    monkeypatch.setattr(ai, "interpret", lambda text, customer: meant)
    asked = {"text": "naaku chakkera, kandi pappu kavali"}
    replies = owner.post("/api/shop/test-message", json=asked).json()["replies"]
    text = " ".join(r["text"] for r in replies)
    assert "Added SUGAR 1 kg × 2" in text and "Added TOOR DAL 1 kg × 1" in text and "could not find dragon" in text


def test_ai_cannot_state_a_price(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setattr(ai, "interpret", lambda t, c: {"intent": "other", "items": [], "quantity": 0,
                                                        "reply": "Sugar is only ₹1 today!"})
    assert "₹1" not in say(owner, "what is special today my friend")["text"]


def test_sarvam_is_used_when_its_key_is_set(monkeypatch):
    sent = []
    content = '<think></think>{"intent": "items", "items": [{"name": "sugar", "quantity": 2}]}'
    monkeypatch.setenv("SARVAM_API_KEY", "k")
    monkeypatch.setattr(ai, "_ask", lambda url, body, header, key: sent.append((url, body))
                        or {"choices": [{"message": {"content": content}}]})
    meant = ai.interpret("2 sugar, call 9876543210", "t")
    assert meant["items"] == [{"name": "sugar", "size": "", "quantity": 2}]
    assert sent[0][0] == ai.SARVAM_URL and "9876543210" not in str(sent[0][1])


def voice(client):
    return client.post("/api/shop/test-voice", files={"file": ("n", b"sound", "audio/webm")}).json()["replies"]


def test_voice_note_is_read_back_and_cannot_place_an_order(owner, monkeypatch):
    do_import(owner)
    monkeypatch.setattr(ai, "voice_available", lambda: True)
    spoken = iter(["Sugar.", "yes."])
    monkeypatch.setattr(ai, "transcribe", lambda audio, mime, customer: next(spoken))
    replies = voice(owner)
    assert "Sugar" in replies[0]["text"] and "How many" in replies[1]["text"]
    for words in ("1", "place", "Ravi", "9876543210"):
        say(owner, words)
    assert "tap" in voice(owner)[1]["text"]
    assert owner.get("/api/orders").json() == []
