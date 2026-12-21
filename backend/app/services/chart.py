from datetime import datetime

from app.engine import (ensure_engine, DAYS, KARANAS, NAKSHATRAS, PAKSHAS, PLANETS, SIGNS, TITHIS, YOGAS,
                        charts, dosha, drik, swe, vimsottari)
from app.models import (Bhava, BhavaPoint, BirthDetails, BirthInput, ChartResponse, DashaPeriod, KpLords, Manglik,
                        NamedIndex, PlanetPosition, Varga)
from app.services.common import jd_to_local_iso, local_jd, make_place


# Vimshottari order starting from Ashwini's lord (Ketu), and each lord's years out of 120.
_VIM_ORDER = [8, 5, 0, 1, 2, 7, 4, 6, 3]  # Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury
_VIM_YEARS = {8: 7, 5: 20, 0: 6, 1: 10, 2: 7, 7: 18, 4: 16, 6: 19, 3: 17}
_NAK_SPAN = 360 / 27


def kp_lords(lon: float) -> KpLords:
    """Star, sub and sub-sub lord of a sidereal longitude. Each level splits its parent span into 9 parts
    in Vimshottari proportion, starting from the parent's own lord."""
    lon %= 360
    nak = min(int(lon // _NAK_SPAN), 26)
    lords = [_VIM_ORDER[nak % 9]]
    start, length = nak * _NAK_SPAN, _NAK_SPAN
    for _ in range(2):
        first = _VIM_ORDER.index(lords[-1])
        for k in range(9):
            lord = _VIM_ORDER[(first + k) % 9]
            part = length * _VIM_YEARS[lord] / 120
            if lon < start + part or k == 8:
                break
            start += part
        lords.append(lord)
        length = part
    s, u, uu = lords
    return KpLords(star=PLANETS[s], star_index=s, sub=PLANETS[u], sub_index=u, sub_sub=PLANETS[uu], sub_sub_index=uu)


def _position(name, sign, deg, lagna_sign, retro=False, index=-1) -> PlanetPosition:
    lon = sign * 30 + deg
    nak, pada, _ = drik.nakshatra_pada(lon)
    return PlanetPosition(
        name=name, planet_index=index, sign=SIGNS[sign], sign_index=sign, degree=round(deg, 4), longitude=round(lon, 4),
        nakshatra=NAKSHATRAS[nak - 1], nakshatra_index=nak, pada=pada,
        house=(sign - lagna_sign) % 12 + 1, retrograde=retro, kp=kp_lords(lon),
    )


def _sign_grid(positions) -> list[list[str]]:
    grid: list[list[str]] = [[] for _ in range(12)]
    for p, (sign, _deg) in positions:
        grid[sign].append("Asc" if p == "L" else PLANETS[p])
    return grid


def _bhava_point(lon: float) -> BhavaPoint:
    lon %= 360
    sign = min(int(lon // 30), 11)
    return BhavaPoint(longitude=round(lon, 4), sign=SIGNS[sign], sign_index=sign, degree=round(lon - sign * 30, 4))


def bhavas(jd: float, place, offset: float, pp) -> tuple[list[Bhava], list[list[str]]]:
    """Sripati Bhava Chalit. The bhava madhyas are the Porphyry cusps (lagna and MC from Swiss Ephemeris, each
    quadrant trisected); each bhava runs from the sandhi (midpoint) with the previous madhya to the one with the next.
    Also returns a grid like the rasi one, with bhava n's occupants in the n-th sign from lagna."""
    mids = list(swe.houses_ex(jd - offset / 24, place.latitude, place.longitude, b"O", flags=swe.FLG_SIDEREAL)[0])
    sandhi = [(mids[h - 1] + ((mids[h] - mids[h - 1]) % 360) / 2) % 360 for h in range(12)]  # start of bhava h+1
    out: list[Bhava] = []
    for h in range(12):
        start, end = sandhi[h], sandhi[(h + 1) % 12]
        inside = [p for p, (s, d) in pp[1:] if ((s * 30 + d) - start) % 360 < (end - start) % 360]
        out.append(Bhava(number=h + 1, start=_bhava_point(start), mid=_bhava_point(mids[h]), end=_bhava_point(end),
                         planets=[PLANETS[p] for p in inside], planet_indexes=list(inside)))
    lagna_sign = pp[0][1][0]
    grid: list[list[str]] = [[] for _ in range(12)]
    grid[lagna_sign].append("Asc")
    for b in out:
        grid[(lagna_sign + b.number - 1) % 12].extend(b.planets)
    return out, grid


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


# Divisional charts in the detailed PDF. Each uses PyJHora's default (Parashari) method for that factor.
VARGA_FACTORS = (2, 3, 4, 7, 10, 12, 60)


def vargas(b: BirthInput) -> list[Varga]:
    _pp, place, jd, _offset = planet_positions(b)
    out = []
    for f in VARGA_FACTORS:
        d = charts.divisional_chart(jd, place, divisional_chart_factor=f)
        out.append(Varga(factor=f, grid=_sign_grid(d), ascendant_sign=d[0][1][0]))
    return out


def birth_chart(b: BirthInput) -> ChartResponse:
    pp, place, jd, offset = planet_positions(b)
    retro = set(drik.planets_in_retrograde(jd, place))
    lagna_sign, lagna_deg = pp[0][1]
    asc = _position("Ascendant", lagna_sign, lagna_deg, lagna_sign)
    planets = [_position(PLANETS[p], s, d, lagna_sign, p in retro, p) for p, (s, d) in pp[1:]]

    d9 = charts.divisional_chart(jd, place, divisional_chart_factor=9)
    bhava_list, bhava_grid = bhavas(jd, place, offset, pp)

    now = datetime.now()
    now_place, _ = make_place(b, now)
    now_jd = local_jd(now.date(), now.time()) - (now_place.timezone - offset) / 24  # birth-offset frame
    balance, balance_ymd, current, current_idx, dashas = _dashas(b, place, now_jd)

    moon = next(p for p in planets if p.planet_index == 1)
    return ChartResponse(
        birth_details=_birth_details(b, place, jd, asc, moon),
        ayanamsa=b.ayanamsa, ayanamsa_degrees=round(drik.get_ayanamsa_value(jd - offset / 24), 6), utc_offset=offset, ascendant=asc, planets=planets,
        rasi=_sign_grid(pp), navamsa=_sign_grid(d9), navamsa_ascendant_sign=d9[0][1][0],
        bhavas=bhava_list, bhava_chart=bhava_grid,
        dasha_balance=balance, dasha_balance_ymd=balance_ymd, current_dasha=current,
        current_dasha_indexes=current_idx, dashas=dashas, manglik=manglik_of(pp),
    )
