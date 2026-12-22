import json
from datetime import date as Date

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response

from app.config import settings
from app.models import (BirthInput, ChartPdfInput, ChartResponse, Location, MatchInput, MatchResponse, OrderCreated,
                        OrderCreateInput, OrderInfo, OrderVerifyInput, PanchangResponse, Pricing)
from app.services import chart, geo, mailer, matching, orders, panchang, pdf

router = APIRouter(prefix="/api")


@router.get("/geo/search")
def geo_search(q: str = Query(min_length=2), limit: int = Query(10, ge=1, le=25)) -> list[dict]:
    return geo.search(q, limit)


@router.post("/chart")
def birth_chart(body: BirthInput) -> ChartResponse:
    return chart.birth_chart(body)


@router.post("/chart/pdf", response_class=Response,
             responses={200: {"content": {"application/pdf": {}}, "description": "The birth chart as a PDF file"},
                        402: {"description": "Payment required"},
                        403: {"description": "PDFs are unavailable, or the order does not cover this PDF"}})
def birth_chart_pdf(body: ChartPdfInput) -> Response:
    if settings.payments_enabled:
        if not body.token:
            raise HTTPException(402, "Payment required")
        order = orders.get_valid(body.token)
        if order is None:
            raise HTTPException(403, "This order is not paid or has expired")
        if not orders.entitles(order, body.birth, body.level):
            raise HTTPException(403, "This order does not cover this chart or report level")
    elif not settings.pdf_free:
        raise HTTPException(403, "PDF downloads are not available")
    return Response(content=pdf.render_chart_pdf(body), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{pdf.pdf_filename(body)}"'})


@router.get("/pricing")
def pricing() -> Pricing:
    return Pricing(enabled=settings.payments_enabled, basic=settings.price_basic_paise,
                   detailed=settings.price_detailed_paise, key_id=settings.razorpay_key_id,
                   seller_name=settings.seller_name)


def _require_payments() -> None:
    if not settings.payments_enabled:
        raise HTTPException(404, "Payments are not enabled")


@router.post("/orders")
def create_order(body: OrderCreateInput) -> OrderCreated:
    _require_payments()
    try:
        o = orders.create_order(body.birth, body.level, body.email, body.lang, body.style, body.labels,
                                body.upgrade_of)
    except orders.OrderError as e:
        raise HTTPException(e.status, e.detail)
    return OrderCreated(token=o["token"], rzp_order_id=o["rzp_order_id"], amount=o["amount_paise"],
                        key_id=settings.razorpay_key_id)


def _info(o) -> OrderInfo:
    status = o["status"]
    if status == "paid" and not orders.is_valid(o):
        status = "expired"
    return OrderInfo(token=o["token"], status=status, level=o["level"], amount=o["amount_paise"],
                     birth=BirthInput.model_validate_json(o["birth_json"]), email=o["email"],
                     paid_at=o["paid_at"], expires_at=o["expires_at"])


@router.post("/orders/verify")
def verify_order(body: OrderVerifyInput, tasks: BackgroundTasks) -> OrderInfo:
    _require_payments()
    if not orders.verify_checkout_signature(body.rzp_order_id, body.rzp_payment_id, body.rzp_signature):
        raise HTTPException(400, "Payment signature is invalid")
    o = orders.mark_paid(body.rzp_order_id, body.rzp_payment_id)
    if o is None:
        raise HTTPException(404, "Unknown order")
    tasks.add_task(mailer.send_order_email, o["token"])
    return _info(o)


@router.get("/orders/{token}")
def get_order(token: str) -> OrderInfo:
    o = orders.get(token)
    if o is None:
        raise HTTPException(404, "Order not found")
    return _info(o)


@router.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request, tasks: BackgroundTasks) -> dict:
    body = await request.body()
    if not orders.verify_webhook_signature(body, request.headers.get("X-Razorpay-Signature", "")):
        raise HTTPException(400, "Invalid webhook signature")
    event = json.loads(body)
    if event.get("event") in ("order.paid", "payment.captured"):
        payment = event.get("payload", {}).get("payment", {}).get("entity", {})
        rzp_order_id, payment_id = payment.get("order_id"), payment.get("id")
        if rzp_order_id and payment_id:
            o = orders.mark_paid(rzp_order_id, payment_id)
            if o is not None:
                tasks.add_task(mailer.send_order_email, o["token"])
    return {"status": "ok"}


@router.get("/panchang")
def daily_panchang(
    date: Date, latitude: float, longitude: float, timezone: str, place_name: str = ""
) -> PanchangResponse:
    try:
        loc = Location(latitude=latitude, longitude=longitude, timezone=timezone, place_name=place_name)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return panchang.daily_panchang(date, loc)


@router.post("/match")
def match(body: MatchInput) -> MatchResponse:
    return matching.match(body)
