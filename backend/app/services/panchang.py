import math
from datetime import date, datetime, time

from app.engine import ensure_engine, DAYS, KARANAS, NAKSHATRAS, PAKSHAS, TITHIS, YOGAS, drik
from app.models import Location, PanchangResponse, TimedElement
from app.services.common import jd_to_local_iso, local_jd, make_place

# (function, index of the end-time in its result, names list)
_ELEMENTS = {
    "tithi": (drik.tithi, 2, TITHIS),
    "nakshatra": (drik.nakshatra, 3, NAKSHATRAS),
    "yoga": (drik.yogam, 2, YOGAS),
    "karana": (drik.karana, 2, KARANAS),
}


def _local_midnight(jd: float) -> float:
    return math.floor(jd + 0.5) - 0.5


def _sequence(kind: str, start_jd: float, stop_jd: float, place) -> list[TimedElement]:
    """Elements of one kind from start_jd until one runs past stop_jd (both local JDs).

    PyJHora gives each element's end as hours from local midnight of the queried date;
    querying again one minute after that end yields the next element.
    """
    fn, end_idx, names = _ELEMENTS[kind]
    out: list[TimedElement] = []
    jd = start_jd
    for _ in range(6):
        res = fn(jd, place)
        num = int(res[0])
        end_jd = _local_midnight(jd) + float(res[end_idx]) / 24
        if end_jd <= jd:  # defensive: never loop backwards
            break
        out.append(TimedElement(name=names[num - 1], number=num, ends_at=jd_to_local_iso(end_jd)))
        if end_jd >= stop_jd:
            break
        jd = end_jd + 1 / 1440
    return out


def _rise_set(fn, jd, place):
    try:
        return fn(jd, place)[1]
    except Exception:
        return None  # e.g. no moonrise on this date


def daily_panchang(d: date, loc: Location) -> PanchangResponse:
    ensure_engine()
    place, offset = make_place(loc, datetime.combine(d, time(12)))
    noon = local_jd(d, time(12))
    sunrise = drik.sunrise(noon, place)
    sunset = drik.sunset(noon, place)
    next_sunrise_jd = drik.sunrise(noon + 1, place)[2]
    sr_jd = sunrise[2]

    seqs = {k: _sequence(k, sr_jd, next_sunrise_jd, place) for k in _ELEMENTS}
    tithi_num = seqs["tithi"][0].number
    vaara = int(drik.vaara(noon, place))
    paksha = 0 if tithi_num <= 15 else 1
    return PanchangResponse(
        date=d, place_name=loc.place_name, utc_offset=offset,
        vaara=DAYS[vaara], vaara_index=vaara,
        paksha=PAKSHAS[paksha], paksha_index=paksha,
        tithi=seqs["tithi"], nakshatra=seqs["nakshatra"], yoga=seqs["yoga"], karana=seqs["karana"],
        sunrise=sunrise[1], sunset=sunset[1],
        moonrise=_rise_set(drik.moonrise, noon, place), moonset=_rise_set(drik.moonset, noon, place),
        rahu_kalam=list(drik.trikalam(noon, place, "raahu kaalam")),
        yamagandam=list(drik.trikalam(noon, place, "yamagandam")),
        gulikai=list(drik.trikalam(noon, place, "gulikai")),
        abhijit_muhurta=[str(x) for x in drik.abhijit_muhurta(noon, place)],
    )
