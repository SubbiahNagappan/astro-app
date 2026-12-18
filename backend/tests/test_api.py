"""Reference values computed with PyJHora (Lahiri) and checked by hand against classical rules.
Chennai, 1996-12-07 10:34 IST."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
CHENNAI = {"latitude": 13.0878, "longitude": 80.2785, "timezone": "Asia/Kolkata", "place_name": "Chennai"}
BIRTH = {"date": "1996-12-07", "time": "10:34", **CHENNAI}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_geo_search():
    r = client.get("/api/geo/search", params={"q": "chennai"}).json()
    assert r[0]["name"].startswith("Chennai") and r[0]["timezone"] == "Asia/Kolkata"


def test_chart_positions():
    r = client.post("/api/chart", json=BIRTH).json()
    assert r["ascendant"]["sign"] == "Capricorn"
    p = {x["name"]: x for x in r["planets"]}
    # Sun ~21.6 deg Scorpio on 7 Dec with Lahiri ayanamsa
    assert p["Sun"]["sign"] == "Scorpio" and abs(p["Sun"]["degree"] - 21.57) < 0.05
    assert p["Moon"]["nakshatra"] == "Swati" and p["Moon"]["pada"] == 1
    assert p["Rahu"]["retrograde"] and abs(p["Ketu"]["longitude"] - (p["Rahu"]["longitude"] + 180) % 360) < 1e-3
    assert p["Mars"]["house"] == 8
    # Swati is ruled by Rahu, so Vimshottari starts in Rahu with ~17.6 years left
    assert r["dashas"][0]["lord"] == "Rahu" and r["dasha_balance"].startswith("17y")
    assert len(r["dashas"][0]["antardashas"]) == 9
    assert sum(len(s) for s in r["rasi"]) == 10 and "Asc" in r["rasi"][9]


def test_dst_offset_used():
    r = client.post("/api/chart", json={"date": "2000-07-01", "time": "12:00", "latitude": 40.71,
                                        "longitude": -74.0, "timezone": "America/New_York"}).json()
    assert r["utc_offset"] == -4.0


def test_panchang():
    r = client.get("/api/panchang", params={"date": "2026-12-12", **CHENNAI}).json()
    assert r["vaara"] == "Saturday"
    assert r["tithi"][0]["name"] == "Tritiya" and r["paksha"] == "Shukla Paksha"
    assert r["nakshatra"][0]["name"] == "Uttara Ashadha"
    assert r["rahu_kalam"][0].startswith("09:")  # Saturday Rahu kalam ~9:00-10:30


def test_match_both_methods():
    body = {"boy": {"birth": BIRTH}, "girl": {"nakshatra": 12, "pada": 2}, "method": "both"}
    r = client.post("/api/match", json=body).json()
    assert r["boy"]["nakshatra"] == "Swati" and r["girl"]["rasi"] == "Virgo"
    k = {x["name"]: x["score"] for x in r["ashtakoota"]["kootas"]}
    assert k["Bhakoot"] == 0 and k["Nadi"] == 8 and k["Graha Maitri"] == 5  # Libra-Virgo 2/12; different nadi
    assert r["ashtakoota"]["total"] == sum(k.values())
    assert len(r["porutham"]["poruthams"]) == 10


def test_match_validation():
    assert client.post("/api/match", json={"boy": {"nakshatra": 1}, "girl": {"nakshatra": 2, "pada": 1}}).status_code == 422
    assert client.post("/api/chart", json={**BIRTH, "timezone": "Mars/Base"}).status_code == 422


def test_fresh_thread_uses_lahiri():
    """Swiss Ephemeris settings are thread-local; a new worker thread must still use Lahiri."""
    import threading
    out = {}
    t = threading.Thread(target=lambda: out.update(r=client.post("/api/chart", json=BIRTH).json()))
    t.start(); t.join()
    sun = next(p for p in out["r"]["planets"] if p["name"] == "Sun")
    assert abs(sun["degree"] - 21.57) < 0.05


def test_i18n_codes_chart():
    r = client.post("/api/chart", json=BIRTH).json()
    p = {x["name"]: x for x in r["planets"]}
    assert p["Sun"]["planet_index"] == 0 and p["Moon"]["planet_index"] == 1 and p["Ketu"]["planet_index"] == 8
    assert r["ascendant"]["planet_index"] == -1 and r["ascendant"]["sign_index"] == 9
    assert r["dashas"][0]["lord_index"] == 7 and r["dasha_balance_ymd"][0] == 17
    assert all(a["lord_index"] in range(9) for a in r["dashas"][0]["antardashas"])
    assert len(r["current_dasha_indexes"]) == 2
    assert r["manglik"]["code"] in ("none", "cancelled", "active")


def test_i18n_codes_panchang():
    r = client.get("/api/panchang", params={"date": "2026-12-12", **CHENNAI}).json()
    assert r["vaara_index"] == 6 and r["paksha_index"] == 0


def test_i18n_codes_match():
    body = {"boy": {"birth": BIRTH}, "girl": {"nakshatra": 12, "pada": 2}, "method": "both"}
    r = client.post("/api/match", json=body).json()
    assert r["boy"]["nakshatra_index"] == 15 and r["girl"]["rasi_index"] == 5
    a = r["ashtakoota"]
    assert [k["code"] for k in a["kootas"]][0] == "varna" and "bhakoot" in a["dosha_codes"]
    assert len(a["dosha_codes"]) == len(a["doshas"]) and a["verdict_code"]
    assert r["porutham"]["poruthams"][-1]["code"] == "vedha" and r["porutham"]["verdict_code"]
    assert r["manglik_note_code"] is None  # girl given by star only, so no Manglik comparison
    both = client.post("/api/match", json={"boy": {"birth": BIRTH}, "girl": {"birth": {**BIRTH, "date": "1998-03-01"}},
                                           "method": "ashtakoota"}).json()
    assert both["manglik_note_code"] in ("match", "mismatch")


def test_birth_details():
    r = client.post("/api/chart", json={**BIRTH, "name": "Test", "gender": "male"}).json()["birth_details"]
    assert r["name"] == "Test" and r["gender"] == "male" and r["latitude"] == 13.0878
    assert r["lagna"] == "Capricorn" and r["rasi"] == "Libra" and r["nakshatra"] == "Swati" and r["pada"] == 1
    assert r["weekday_index"] == 6 and r["vedic_weekday_index"] == 6  # Saturday, born after sunrise
    assert r["tithi"]["number"] == 27 and r["paksha_index"] == 1      # Krishna Dwadashi (new moon 10 Dec 1996)
    assert r["yoga"]["number"] == 5 and r["karana"]["number"] == 53
    assert r["sunrise"].startswith("06:2") and r["sunset"].startswith("17:3")


def test_vedic_day_before_sunrise():
    r = client.post("/api/chart", json={**BIRTH, "time": "04:00"}).json()["birth_details"]
    assert r["weekday_index"] == 6 and r["vedic_weekday_index"] == 5  # civil Saturday, vaara still Friday
    assert client.post("/api/chart", json={**BIRTH, "gender": "x"}).status_code == 422


def test_ayanamsa_options():
    from typing import get_args
    from app.engine import AYANAMSAS
    from app.models import Ayanamsa
    assert set(get_args(Ayanamsa)) == set(AYANAMSAS)

    def sun(r):
        return next(p for p in r["planets"] if p["name"] == "Sun")["longitude"]

    lahiri = client.post("/api/chart", json=BIRTH).json()
    assert lahiri["ayanamsa"] == "LAHIRI" and abs(lahiri["ayanamsa_degrees"] - 23.81) < 0.02
    for mode in AYANAMSAS:
        r = client.post("/api/chart", json={**BIRTH, "ayanamsa": mode}).json()
        assert r["ayanamsa"] == mode
        # A different ayanamsa shifts every sidereal longitude by the difference in ayanamsa.
        diff = (lahiri["ayanamsa_degrees"] - r["ayanamsa_degrees"])
        assert abs((sun(r) - sun(lahiri)) - diff) < 0.01, mode
    raman = client.post("/api/chart", json={**BIRTH, "ayanamsa": "RAMAN"}).json()
    assert raman["ayanamsa_degrees"] < lahiri["ayanamsa_degrees"] - 1  # Raman is ~1.4 deg smaller

    # The choice must not leak into later requests on the same worker thread.
    assert abs(sun(client.post("/api/chart", json=BIRTH).json()) - sun(lahiri)) < 1e-6
    assert client.post("/api/chart", json={**BIRTH, "ayanamsa": "SENTHIL"}).status_code == 422
    assert client.post("/api/chart", json={**BIRTH, "ayanamsa": "TRUE_CITRA"}).status_code == 422
