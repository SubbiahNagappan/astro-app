from app.engine import ensure_engine, NAKSHATRAS, SIGNS, Ashtakoota, const, drik
from app.models import MatchInput, MatchPerson, MatchResponse, PersonStar
from app.services.chart import manglik_of, planet_positions

ASHTAKOOTA = [("varna", "Varna", 1), ("vashya", "Vashya", 2), ("gana", "Gana", 6), ("tara", "Tara (Dina)", 3),
              ("yoni", "Yoni", 4), ("graha_maitri", "Graha Maitri", 5), ("bhakoot", "Bhakoot", 7),
              ("nadi", "Nadi", 8)]
SOUTH = const.CHART_STYLE.SOUTH_INDIAN_REGULAR


def _star(p: MatchPerson):
    """-> (nakshatra 1..27, pada 1..4, PersonStar)"""
    manglik = None
    if p.birth is not None:
        pp, *_ = planet_positions(p.birth)
        sign, deg = pp[2][1]  # Moon
        nak, pada, _ = drik.nakshatra_pada(sign * 30 + deg)
        manglik = manglik_of(pp)
    else:
        nak, pada = p.nakshatra, p.pada
    rasi = int(((nak - 1) * 4 + (pada - 1)) // 9)  # 9 padas per sign
    return nak, pada, PersonStar(nakshatra=NAKSHATRAS[nak - 1], nakshatra_index=nak, pada=pada,
                                 rasi=SIGNS[rasi], rasi_index=rasi, manglik=manglik)


def _ashtakoota(bn, bp, gn, gp) -> dict:
    r = Ashtakoota(bn, bp, gn, gp, method="North").compatibility_score()
    kootas = [{"code": c, "name": n, "score": float(r[i]), "max": m} for i, (c, n, m) in enumerate(ASHTAKOOTA)]
    total = float(r[8])
    doshas, dosha_codes = [], []
    if r[7] == 0:
        doshas.append("Nadi dosha (Nadi = 0)")
        dosha_codes.append("nadi")
    if r[6] == 0:
        doshas.append("Bhakoot dosha (Bhakoot = 0)")
        dosha_codes.append("bhakoot")
    if total >= 32:
        code, verdict = "excellent", "Excellent match"
    elif total >= 25:
        code, verdict = "very_good", "Very good match"
    elif total >= 18:
        code, verdict = "acceptable", "Acceptable match"
    else:
        code, verdict = "below_18", "Not recommended (below 18 gunas)"
    return {"kootas": kootas, "total": total, "max": 36, "verdict": verdict, "verdict_code": code,
            "doshas": doshas, "dosha_codes": dosha_codes}


def _porutham(bn, bp, gn, gp) -> dict:
    r = Ashtakoota(bn, bp, gn, gp, method=SOUTH).compatibility_score()
    names = [("dina", "Dina", r[3]), ("gana", "Gana", r[2]), ("mahendra", "Mahendra", r[9]),
             ("stree_deergha", "Stree Deergha", r[12]), ("yoni", "Yoni", r[4]), ("rasi", "Rasi", r[6]),
             ("rasi_adhipathi", "Rasi Adhipathi", r[5]), ("vasya", "Vasya", r[1]),
             ("rajju", "Rajju", r[11]), ("vedha", "Vedha", r[10])]
    poruthams = [{"code": c, "name": n, "matched": bool(v)} for c, n, v in names]
    matched = sum(p["matched"] for p in poruthams)
    minimum_met = bool(r[13])
    if not r[11]:
        code, verdict = "rajju_fails", "Not recommended (Rajju porutham fails)"
    elif not r[10]:
        code, verdict = "vedha_fails", "Not recommended (Vedha porutham fails)"
    elif minimum_met and matched >= 6:
        code, verdict = "good", "Good match"
    elif minimum_met:
        code, verdict = "average", "Average match (minimum poruthams met)"
    else:
        code, verdict = "minimum_not_met", "Not recommended (minimum poruthams not met)"
    return {"poruthams": poruthams, "matched": matched, "total": 10,
            "minimum_met": minimum_met, "verdict": verdict, "verdict_code": code}


def match(inp: MatchInput) -> MatchResponse:
    ensure_engine()
    bn, bp, boy = _star(inp.boy)
    gn, gp, girl = _star(inp.girl)
    res = MatchResponse(boy=boy, girl=girl)
    if inp.method in ("ashtakoota", "both"):
        res.ashtakoota = _ashtakoota(bn, bp, gn, gp)
    if inp.method in ("porutham", "both"):
        res.porutham = _porutham(bn, bp, gn, gp)
    if boy.manglik and girl.manglik:
        b = boy.manglik.is_manglik and not boy.manglik.cancelled
        g = girl.manglik.is_manglik and not girl.manglik.cancelled
        res.manglik_note_code = "match" if b == g else "mismatch"
        res.manglik_note = ("Manglik status matches" if b == g
                            else "Manglik mismatch: only one partner has an active Manglik dosha")
    return res
