from datetime import datetime

from app.engine import (ensure_engine, DAYS, KARANAS, NAKSHATRAS, PAKSHAS, PLANETS, SIGNS, TITHIS, YOGAS,
                        charts, dosha, drik, vimsottari)
from app.models import BirthDetails, BirthInput, ChartResponse, DashaPeriod, Manglik, NamedIndex, PlanetPosition
from app.services.common import jd_to_local_iso, local_jd, make_place


def _position(name, sign, deg, lagna_sign, retro=False, index=-1) -> PlanetPosition:
    lon = sign * 30 + deg
    nak, pada, _ = drik.nakshatra_pada(lon)
    return PlanetPosition(
        name=name, planet_index=index, sign=SIGNS[sign], sign_index=sign, degree=round(deg, 4), longitude=round(lon, 4),
        nakshatra=NAKSHATRAS[nak - 1], nakshatra_index=nak, pada=pada,
        house=(sign - lagna_sign) % 12 + 1, retrograde=retro,
    )


def _sign_grid(positions) -> list[list[str]]:
    grid: list[list[str]] = [[] for _ in range(12)]
    for p, (sign, _deg) in positions:
        grid[sign].append("Asc" if p == "L" else PLANETS[p])
    return grid


def planet_positions(b: BirthInput):
    """Raw PyJHora D1 positions plus place/jd, shared with matching."""
    ensure_engine(b.ayanamsa)
    place, offset = make_place(b, datetime.combine(b.date, b.time))
    jd = local_jd(b.date, b.time)
    return charts.rasi_chart(jd, place), place, jd, offset


def manglik_of(pp) -> Manglik:
    is_m, has_exc, _ = dosha.manglik(pp)
    if not is_m:
        code, note = "none", "Not Manglik"
    elif has_exc:
        code, note = "cancelled", "Mars is in a Manglik house, but classical exceptions cancel the dosha"
    else:
        code, note = "active", "Manglik (Mars in 2, 4, 7, 8 or 12 from lagna)"
    return Manglik(is_manglik=bool(is_m), cancelled=bool(is_m and has_exc), code=code, note=note)


def _dashas(b: BirthInput, place, now_jd: float):
    balance, rows = vimsottari.get_dhasa_antardhasa(
        (b.date.year, b.date.month, b.date.day), (b.time.hour, b.time.minute, b.time.second),
        place, dhasa_level_index=2, return_exact_bounds=True)
    mahas: list[DashaPeriod] = []
    current, current_idx = "", []
    for lords, start, end, _dur in rows:
        maha, antara = PLANETS[lords[0]], PLANETS[lords[1]]
        if not mahas or mahas[-1].lord != maha:
            mahas.append(DashaPeriod(lord=maha, lord_index=lords[0], start=jd_to_local_iso(start), end=""))
        mahas[-1].antardashas.append(DashaPeriod(lord=antara, lord_index=lords[1],
                                                 start=jd_to_local_iso(start), end=jd_to_local_iso(end)))
        mahas[-1].end = jd_to_local_iso(end)
        if start <= now_jd < end:
            current, current_idx = f"{maha} / {antara}", [int(lords[0]), int(lords[1])]
    y, m, d = (int(x) for x in balance)
    return f"{y}y {m}m {d}d", [y, m, d], current, current_idx, mahas


def _birth_details(b: BirthInput, place, jd: float, asc: PlanetPosition, moon: PlanetPosition) -> BirthDetails:
    """Panchang elements at the birth instant (not at sunrise, as a daily Panchang shows)."""
    tithi = int(drik.tithi(jd, place)[0])
    yoga = int(drik.yogam(jd, place)[0])
    karana = int(drik.karana(jd, place)[0])
    civil, vedic = int(drik.civil_weekday(jd)), int(drik.vaara(jd, place))
    paksha = 0 if tithi <= 15 else 1
    return BirthDetails(
        name=b.name, gender=b.gender, date=b.date, time=b.time, place_name=b.place_name,
        latitude=b.latitude, longitude=b.longitude, timezone=b.timezone,
        lagna=asc.sign, lagna_index=asc.sign_index, rasi=moon.sign, rasi_index=moon.sign_index,
        nakshatra=moon.nakshatra, nakshatra_index=moon.nakshatra_index, pada=moon.pada,
        weekday=DAYS[civil], weekday_index=civil, vedic_weekday=DAYS[vedic], vedic_weekday_index=vedic,
        paksha=PAKSHAS[paksha], paksha_index=paksha,
        tithi=NamedIndex(name=TITHIS[tithi - 1], number=tithi),
        yoga=NamedIndex(name=YOGAS[yoga - 1], number=yoga),
        karana=NamedIndex(name=KARANAS[karana - 1], number=karana),
        sunrise=drik.sunrise(jd, place)[1], sunset=drik.sunset(jd, place)[1],
    )


def birth_chart(b: BirthInput) -> ChartResponse:
    pp, place, jd, offset = planet_positions(b)
    retro = set(drik.planets_in_retrograde(jd, place))
    lagna_sign, lagna_deg = pp[0][1]
    asc = _position("Ascendant", lagna_sign, lagna_deg, lagna_sign)
    planets = [_position(PLANETS[p], s, d, lagna_sign, p in retro, p) for p, (s, d) in pp[1:]]

    d9 = charts.divisional_chart(jd, place, divisional_chart_factor=9)

    now = datetime.now()
    now_place, _ = make_place(b, now)
    now_jd = local_jd(now.date(), now.time()) - (now_place.timezone - offset) / 24  # birth-offset frame
    balance, balance_ymd, current, current_idx, dashas = _dashas(b, place, now_jd)

    moon = next(p for p in planets if p.planet_index == 1)
    return ChartResponse(
        birth_details=_birth_details(b, place, jd, asc, moon),
        ayanamsa=b.ayanamsa, ayanamsa_degrees=round(drik.get_ayanamsa_value(jd - offset / 24), 6), utc_offset=offset, ascendant=asc, planets=planets,
        rasi=_sign_grid(pp), navamsa=_sign_grid(d9), navamsa_ascendant_sign=d9[0][1][0],
        dasha_balance=balance, dasha_balance_ymd=balance_ymd, current_dasha=current,
        current_dasha_indexes=current_idx, dashas=dashas, manglik=manglik_of(pp),
    )
