from datetime import date, datetime, time, timedelta

from app.engine import drik, swe, utils
from app.models import Location
from app.services import geo


def make_place(loc: Location, local_dt: datetime) -> tuple[drik.Place, float]:
    offset = geo.utc_offset_hours(loc.timezone, local_dt)
    place = drik.Place(loc.place_name or "place", loc.latitude, loc.longitude, offset, elevation=0)
    return place, offset


def local_jd(d: date, t: time) -> float:
    """PyJHora works with Julian days in *local* clock time."""
    return utils.julian_day_number(drik.Date(d.year, d.month, d.day), (t.hour, t.minute, t.second))


def jd_to_local_iso(jd_local: float) -> str:
    y, m, d, h = swe.revjul(jd_local)
    return (datetime(y, m, d) + timedelta(hours=h)).replace(microsecond=0).isoformat(timespec="minutes")


def hours_to_iso(d: date, hours: float) -> str:
    """Hours from local midnight of d (may be >24 or <0) to an ISO local datetime."""
    return (datetime.combine(d, time()) + timedelta(hours=hours)).isoformat(timespec="minutes")
