"""Paid PDF orders: a small SQLite store plus the Razorpay order API and signature checks.

A paid order entitles its holder to the PDF of one chart (birth_hash) at its level; detailed covers basic.
The token is the customer-facing order ID: whoever has it can re-download until the order expires."""
import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx

from app.config import settings
from app.models import BirthInput

RAZORPAY_API = "https://api.razorpay.com/v1"
LEVELS = {"basic": 0, "detailed": 1}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    rzp_order_id TEXT UNIQUE,
    rzp_payment_id TEXT,
    status TEXT NOT NULL DEFAULT 'created',
    level TEXT NOT NULL,
    amount_paise INTEGER NOT NULL,
    upgrade_of TEXT,
    birth_json TEXT NOT NULL,
    birth_hash TEXT NOT NULL,
    email TEXT NOT NULL,
    lang TEXT NOT NULL,
    style TEXT NOT NULL,
    labels_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    paid_at TEXT,
    expires_at TEXT,
    emailed_at TEXT
);
CREATE INDEX IF NOT EXISTS orders_birth_hash ON orders(birth_hash);
"""
_init_lock = threading.Lock()
_initialised: set[str] = set()


class OrderError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status, self.detail = status, detail


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _connect() -> sqlite3.Connection:
    path = settings.db_path
    with _init_lock:
        if str(path) not in _initialised:
            path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(path)) as c:
                c.executescript(_SCHEMA)
            _initialised.add(str(path))
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def birth_hash(b: BirthInput) -> str:
    canon = {
        "name": b.name.strip(), "gender": b.gender, "date": b.date.isoformat(),
        "time": b.time.strftime("%H:%M"), "lat": round(b.latitude, 4), "lon": round(b.longitude, 4),
        "tz": b.timezone, "ayanamsa": b.ayanamsa,
    }
    return hashlib.sha256(json.dumps(canon, sort_keys=True).encode()).hexdigest()


def get(token: str) -> Optional[sqlite3.Row]:
    with closing(_connect()) as c:
        return c.execute("SELECT * FROM orders WHERE token = ?", (token,)).fetchone()


def get_by_rzp(rzp_order_id: str) -> Optional[sqlite3.Row]:
    with closing(_connect()) as c:
        return c.execute("SELECT * FROM orders WHERE rzp_order_id = ?", (rzp_order_id,)).fetchone()


def is_valid(order: Optional[sqlite3.Row]) -> bool:
    return (order is not None and order["status"] == "paid" and order["expires_at"] is not None
            and datetime.fromisoformat(order["expires_at"]) > _now())


def get_valid(token: str) -> Optional[sqlite3.Row]:
    order = get(token)
    return order if is_valid(order) else None


def entitles(order: sqlite3.Row, birth: BirthInput, level: str) -> bool:
    return order["birth_hash"] == birth_hash(birth) and LEVELS[order["level"]] >= LEVELS[level]


def price_for(level: str, upgrade_of: Optional[str], birth: BirthInput) -> int:
    """Server-side price; an upgrade from a paid basic order of the same chart costs the difference."""
    price = settings.price(level)
    if upgrade_of:
        base = get_valid(upgrade_of)
        if base is None or base["birth_hash"] != birth_hash(birth):
            raise OrderError(400, "The order to upgrade is not a paid order for this chart")
        if LEVELS[base["level"]] >= LEVELS[level]:
            raise OrderError(400, "This chart's PDF is already paid for")
        price -= settings.price(base["level"])
    return max(price, 100)  # Razorpay's minimum is 1 INR


def rzp_create_order(amount_paise: int, receipt: str) -> str:
    """Create a Razorpay order and return its id (order_...)."""
    r = httpx.post(f"{RAZORPAY_API}/orders", auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                   json={"amount": amount_paise, "currency": "INR", "receipt": receipt[:40]}, timeout=15)
    if r.status_code >= 400:
        raise OrderError(502, f"Payment gateway error: {r.text[:200]}")
    return r.json()["id"]


def create_order(birth: BirthInput, level: str, email: str, lang: str, style: str,
                 labels: dict[str, str], upgrade_of: Optional[str]) -> sqlite3.Row:
    amount = price_for(level, upgrade_of, birth)
    token = secrets.token_urlsafe(24)
    rzp_id = rzp_create_order(amount, receipt=token)
    with closing(_connect()) as c, c:
        c.execute(
            """INSERT INTO orders (token, rzp_order_id, level, amount_paise, upgrade_of, birth_json, birth_hash,
                                   email, lang, style, labels_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (token, rzp_id, level, amount, upgrade_of, birth.model_dump_json(), birth_hash(birth),
             email, lang, style, json.dumps(labels, ensure_ascii=False), _now().isoformat()))
    return get(token)


def mark_paid(rzp_order_id: str, payment_id: str) -> Optional[sqlite3.Row]:
    """Idempotent: the checkout callback and the webhook may both arrive."""
    paid_at = _now()
    expires = paid_at + timedelta(days=settings.order_valid_days)
    with closing(_connect()) as c, c:
        c.execute("""UPDATE orders SET status = 'paid', rzp_payment_id = ?, paid_at = ?, expires_at = ?
                     WHERE rzp_order_id = ? AND status != 'paid'""",
                  (payment_id, paid_at.isoformat(), expires.isoformat(), rzp_order_id))
    return get_by_rzp(rzp_order_id)


def claim_email(token: str) -> bool:
    """True exactly once per order, so the receipt is sent once even if verify and the webhook race."""
    with closing(_connect()) as c, c:
        cur = c.execute("UPDATE orders SET emailed_at = ? WHERE token = ? AND emailed_at IS NULL",
                        (_now().isoformat(), token))
        return cur.rowcount == 1


def release_email(token: str) -> None:
    with closing(_connect()) as c, c:
        c.execute("UPDATE orders SET emailed_at = NULL WHERE token = ?", (token,))


def _hmac(secret: str, msg: bytes) -> str:
    return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()


def verify_checkout_signature(rzp_order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_key_secret:
        return False
    return hmac.compare_digest(_hmac(settings.razorpay_key_secret, f"{rzp_order_id}|{payment_id}".encode()), signature)


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    if not settings.razorpay_webhook_secret:
        return False
    return hmac.compare_digest(_hmac(settings.razorpay_webhook_secret, body), signature)
