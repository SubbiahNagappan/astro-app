"""Place search on PyJHora's bundled offline GeoNames database (no network calls),
and timezone offsets with historical DST via the IANA database."""
import sqlite3
import unicodedata
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import jhora
from timezonefinder import TimezoneFinder

_DB = Path(jhora.__file__).parent / "data" / "geonames_places_5k.db"
_tf = TimezoneFinder()


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(text.lower().replace(",", " ").split())


@lru_cache(maxsize=1)
def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{_DB}?mode=ro", uri=True, check_same_thread=False)
    return conn


@lru_cache(maxsize=2048)
def timezone_name(lat: float, lon: float) -> str:
    return _tf.timezone_at(lat=lat, lng=lon) or "UTC"


def search(query: str, limit: int = 10) -> list[dict]:
    q = _norm(query)
    if len(q) < 2:
        return []
    rows = _conn().execute(
        """
        SELECT DISTINCT p.id, p.display_label, p.latitude, p.longitude, p.elevation
        FROM aliases a JOIN places p ON p.id = a.place_id
        WHERE a.alias_norm LIKE ? OR p.display_label_norm LIKE ?
        ORDER BY (p.display_label_norm LIKE ?) DESC,
                 (a.is_primary = 1 AND a.alias_norm LIKE ?) DESC,
                 (a.alias_norm = ?) DESC,
                 length(p.display_label)
        LIMIT ?
        """,
        (q + "%", q + "%", q + "%", q + "%", q, limit * 3),
    ).fetchall()
    seen, out = set(), []
    for pid, label, lat, lon, elev in rows:
        if pid in seen:
            continue
        seen.add(pid)
        out.append({"name": label, "latitude": lat, "longitude": lon,
                    "elevation": elev, "timezone": timezone_name(lat, lon)})
        if len(out) == limit:
            break
    return out


def utc_offset_hours(tz: str, local: datetime) -> float:
    """UTC offset in hours for a naive local datetime in the given IANA zone (DST-aware)."""
    off = local.replace(tzinfo=ZoneInfo(tz)).utcoffset()
    return off.total_seconds() / 3600 if off else 0.0
