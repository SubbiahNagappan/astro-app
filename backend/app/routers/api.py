from datetime import date as Date

from fastapi import APIRouter, HTTPException, Query, Response

from app.models import BirthInput, ChartPdfInput, ChartResponse, Location, MatchInput, MatchResponse, PanchangResponse
from app.services import chart, geo, matching, panchang, pdf

router = APIRouter(prefix="/api")


@router.get("/geo/search")
def geo_search(q: str = Query(min_length=2), limit: int = Query(10, ge=1, le=25)) -> list[dict]:
    return geo.search(q, limit)


@router.post("/chart")
def birth_chart(body: BirthInput) -> ChartResponse:
    return chart.birth_chart(body)


@router.post("/chart/pdf", response_class=Response,
             responses={200: {"content": {"application/pdf": {}}, "description": "The birth chart as a PDF file"}})
def birth_chart_pdf(body: ChartPdfInput) -> Response:
    return Response(content=pdf.render_chart_pdf(body), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{pdf.pdf_filename(body)}"'})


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
