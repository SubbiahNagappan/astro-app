from datetime import date as Date

from fastapi import APIRouter, HTTPException, Query

from app.models import BirthInput, ChartResponse, Location, MatchInput, MatchResponse, PanchangResponse
from app.services import chart, geo, matching, panchang

router = APIRouter(prefix="/api")


@router.get("/geo/search")
def geo_search(q: str = Query(min_length=2), limit: int = Query(10, ge=1, le=25)) -> list[dict]:
    return geo.search(q, limit)


@router.post("/chart")
def birth_chart(body: BirthInput) -> ChartResponse:
    return chart.birth_chart(body)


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
