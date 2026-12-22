"""Settings from the environment (and backend/.env if present). Tests change attributes of `settings` directly."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _flag(name: str) -> bool:
    return _env(name).lower() in ("1", "true", "yes", "on")


@dataclass
class Settings:
    payments_enabled: bool = field(default_factory=lambda: _flag("PAYMENTS_ENABLED"))
    # Only matters while payments are off: without it the PDF endpoint refuses, so a config slip never gives PDFs away.
    pdf_free: bool = field(default_factory=lambda: _flag("PDF_FREE"))
    razorpay_key_id: str = field(default_factory=lambda: _env("RAZORPAY_KEY_ID"))
    razorpay_key_secret: str = field(default_factory=lambda: _env("RAZORPAY_KEY_SECRET"))
    razorpay_webhook_secret: str = field(default_factory=lambda: _env("RAZORPAY_WEBHOOK_SECRET"))
    price_basic_paise: int = field(default_factory=lambda: int(_env("PRICE_BASIC_PAISE", "9900")))
    price_detailed_paise: int = field(default_factory=lambda: int(_env("PRICE_DETAILED_PAISE", "24900")))
    order_valid_days: int = field(default_factory=lambda: int(_env("ORDER_VALID_DAYS", "30")))
    db_path: Path = field(default_factory=lambda: BACKEND_DIR / _env("DB_PATH", "data/orders.db"))

    smtp_host: str = field(default_factory=lambda: _env("SMTP_HOST"))
    smtp_port: int = field(default_factory=lambda: int(_env("SMTP_PORT", "587")))
    smtp_user: str = field(default_factory=lambda: _env("SMTP_USER"))
    smtp_password: str = field(default_factory=lambda: _env("SMTP_PASSWORD"))
    mail_from: str = field(default_factory=lambda: _env("MAIL_FROM"))
    public_base_url: str = field(default_factory=lambda: _env("PUBLIC_BASE_URL", "http://localhost:5173").rstrip("/"))

    seller_name: str = field(default_factory=lambda: _env("SELLER_NAME", "Seyon Astrology"))
    seller_gstin: str = field(default_factory=lambda: _env("SELLER_GSTIN"))

    def price(self, level: str) -> int:
        return self.price_detailed_paise if level == "detailed" else self.price_basic_paise


settings = Settings()
