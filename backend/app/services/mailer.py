"""Order receipt e-mail with the PDF attached, sent over SMTP after payment."""
import json
import logging
import smtplib
import sqlite3
import ssl
from email.message import EmailMessage

from app.config import settings
from app.models import BirthInput, ChartPdfInput
from app.services import orders, pdf

log = logging.getLogger(__name__)
GST_RATE = 0.18


def _rupees(paise: int) -> str:
    return f"₹{paise / 100:,.2f}"


def gst_line(amount_paise: int) -> str:
    if not settings.seller_gstin:
        return "Supplier not registered under GST; no GST charged."
    taxable = round(amount_paise / (1 + GST_RATE))
    return (f"GSTIN: {settings.seller_gstin}. Price includes GST @18%: taxable value {_rupees(taxable)}, "
            f"GST {_rupees(amount_paise - taxable)}.")


def order_pdf_input(order: sqlite3.Row) -> ChartPdfInput:
    return ChartPdfInput(birth=BirthInput.model_validate_json(order["birth_json"]), level=order["level"],
                         style=order["style"], lang=order["lang"], labels=json.loads(order["labels_json"]))


def build_message(order: sqlite3.Row) -> EmailMessage:
    inp = order_pdf_input(order)
    link = f"{settings.public_base_url}/download/{order['token']}"
    who = inp.birth.name or "your birth chart"
    msg = EmailMessage()
    msg["Subject"] = f"Your {order['level']} birth chart PDF – {settings.seller_name}"
    msg["From"] = settings.mail_from or settings.smtp_user
    msg["To"] = order["email"]
    msg.set_content(
        f"Thank you for your purchase.\n\n"
        f"Order ID: {order['token']}\n"
        f"Chart: {who}, born {inp.birth.date.isoformat()} {inp.birth.time.strftime('%H:%M')}\n"
        f"Report: {order['level'].capitalize()} PDF\n"
        f"Amount paid: {_rupees(order['amount_paise'])} (payment {order['rzp_payment_id']})\n"
        f"{gst_line(order['amount_paise'])}\n\n"
        f"The PDF is attached. You can download it again, in any language or chart style, until "
        f"{order['expires_at'][:10]}:\n{link}\n\n"
        f"{settings.seller_name}\n")
    msg.add_attachment(pdf.render_chart_pdf(inp), maintype="application", subtype="pdf",
                       filename=pdf.pdf_filename(inp))
    return msg


def _send(msg: EmailMessage) -> None:
    ctx = ssl.create_default_context()
    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=ctx, timeout=30) as s:
            s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as s:
            s.starttls(context=ctx)
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)


def send_order_email(token: str) -> None:
    """Background task: e-mail the receipt and PDF once per paid order."""
    if not settings.smtp_host:
        log.info("SMTP not configured; not e-mailing order %s", token)
        return
    order = orders.get_valid(token)
    if order is None or not orders.claim_email(token):
        return
    try:
        _send(build_message(order))
    except Exception:
        log.exception("Could not e-mail order %s", token)
        orders.release_email(token)  # let the webhook or a later verify retry
