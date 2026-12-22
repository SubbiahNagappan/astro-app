"""Paid PDF downloads, with Razorpay's order API stubbed and signatures computed with test secrets."""
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, settings
from app.main import app
from app.services import mailer, orders

client = TestClient(app)
BIRTH = {"name": "Ravi", "date": "1996-12-07", "time": "10:34", "latitude": 13.0878, "longitude": 80.2785,
         "timezone": "Asia/Kolkata", "place_name": "Chennai"}
KEY_SECRET, HOOK_SECRET = "test_key_secret", "test_hook_secret"


@pytest.fixture(autouse=True)
def payments(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "payments_enabled", True)
    monkeypatch.setattr(settings, "razorpay_key_id", "rzp_test_x")
    monkeypatch.setattr(settings, "razorpay_key_secret", KEY_SECRET)
    monkeypatch.setattr(settings, "razorpay_webhook_secret", HOOK_SECRET)
    monkeypatch.setattr(settings, "db_path", tmp_path / "orders.db")
    monkeypatch.setattr(settings, "smtp_host", "smtp.test")
    counter = iter(range(1, 1000))
    monkeypatch.setattr(orders, "rzp_create_order", lambda amount, receipt: f"order_{next(counter)}")
    sent = []
    monkeypatch.setattr(mailer, "_send", lambda msg: sent.append(msg))
    return sent


def sign(order_id: str, payment_id: str) -> str:
    return hmac.new(KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()


def create(level="basic", birth=BIRTH, **extra):
    r = client.post("/api/orders", json={"birth": birth, "level": level, "email": "a@example.com", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def pay(o, payment_id="pay_1"):
    r = client.post("/api/orders/verify", json={"rzp_order_id": o["rzp_order_id"], "rzp_payment_id": payment_id,
                                                "rzp_signature": sign(o["rzp_order_id"], payment_id)})
    assert r.status_code == 200, r.text
    return r.json()


def pdf(level, token=None, birth=BIRTH):
    return client.post("/api/chart/pdf", json={"birth": birth, "level": level, "token": token})


def test_pricing():
    r = client.get("/api/pricing").json()
    assert r["enabled"] and r["basic"] == 9900 and r["detailed"] == 24900 and r["key_id"] == "rzp_test_x"


def test_order_price_is_server_side():
    assert create("basic", amount=1)["amount"] == 9900
    assert create("detailed")["amount"] == 24900


def test_bad_signature_rejected():
    o = create()
    r = client.post("/api/orders/verify", json={"rzp_order_id": o["rzp_order_id"], "rzp_payment_id": "pay_1",
                                                "rzp_signature": "0" * 64})
    assert r.status_code == 400
    assert client.get(f"/api/orders/{o['token']}").json()["status"] == "created"


def test_paid_basic_download_and_email(payments):
    assert pdf("basic").status_code == 402
    o = create()
    assert pdf("basic", o["token"]).status_code == 403  # not paid yet
    info = pay(o)
    assert info["status"] == "paid" and info["expires_at"]
    r = pdf("basic", o["token"])
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert pdf("detailed", o["token"]).status_code == 403
    assert pdf("basic", o["token"], {**BIRTH, "name": "Someone else"}).status_code == 403
    assert len(payments) == 1 and payments[0]["To"] == "a@example.com"
    assert any(p.get_filename().endswith("-basic.pdf") for p in payments[0].iter_attachments())


def test_upgrade_costs_difference():
    basic = create()
    with_unpaid = client.post("/api/orders", json={"birth": BIRTH, "level": "detailed", "email": "a@example.com",
                                                   "upgrade_of": basic["token"]})
    assert with_unpaid.status_code == 400
    pay(basic)
    up = create("detailed", upgrade_of=basic["token"])
    assert up["amount"] == 15000
    other = client.post("/api/orders", json={"birth": {**BIRTH, "time": "11:00"}, "level": "detailed",
                                             "email": "a@example.com", "upgrade_of": basic["token"]})
    assert other.status_code == 400
    pay(up, "pay_2")
    assert pdf("detailed", up["token"]).status_code == 200
    assert pdf("basic", up["token"]).status_code == 200


def test_webhook_marks_paid_once(payments):
    o = create()
    body = json.dumps({"event": "order.paid", "payload": {"payment": {"entity": {
        "id": "pay_9", "order_id": o["rzp_order_id"]}}}}).encode()
    good = hmac.new(HOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    assert client.post("/api/webhooks/razorpay", content=body,
                       headers={"X-Razorpay-Signature": "bad"}).status_code == 400
    for _ in range(2):
        assert client.post("/api/webhooks/razorpay", content=body,
                           headers={"X-Razorpay-Signature": good}).status_code == 200
    pay(o, "pay_9")  # the checkout callback arriving too changes nothing
    info = client.get(f"/api/orders/{o['token']}").json()
    assert info["status"] == "paid"
    assert len(payments) == 1


def test_gst_line(monkeypatch):
    assert "not registered" in mailer.gst_line(9900)
    monkeypatch.setattr(settings, "seller_gstin", "33ABCDE1234F1Z5")
    line = mailer.gst_line(11800)
    assert "33ABCDE1234F1Z5" in line and "₹100.00" in line and "₹18.00" in line


def test_pdf_free_is_off_unless_set(monkeypatch):
    monkeypatch.delenv("PDF_FREE", raising=False)
    monkeypatch.delenv("PAYMENTS_ENABLED", raising=False)
    s = Settings()
    assert not s.pdf_free and not s.payments_enabled
    monkeypatch.setenv("PDF_FREE", "true")
    assert Settings().pdf_free


def test_pdf_free_does_not_bypass_payment(monkeypatch):
    monkeypatch.setattr(settings, "pdf_free", True)
    assert pdf("basic").status_code == 402
    assert pdf("basic", create()["token"]).status_code == 403


def test_payments_disabled_refuses_pdf_unless_free(monkeypatch):
    monkeypatch.setattr(settings, "payments_enabled", False)
    monkeypatch.setattr(settings, "pdf_free", False)
    assert pdf("basic").status_code == 403
    assert pdf("detailed").status_code == 403
    monkeypatch.setattr(settings, "pdf_free", True)
    assert pdf("detailed").status_code == 200
    assert client.post("/api/orders", json={"birth": BIRTH, "level": "basic", "email": "a@example.com"}).status_code == 404
