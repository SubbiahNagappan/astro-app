"""Single place where PyJHora is imported and configured.

PyJHora keeps settings (ayanamsa, language) in module globals, so they are set
once here at import time and never changed per request.
"""
import contextlib
import io
import threading

import swisseph as swe

# PyJHora prints sys.path noise on import; keep the server log clean.
with contextlib.redirect_stdout(io.StringIO()):
    from jhora import const, utils
    from jhora.horoscope.chart import charts, dosha
    from jhora.horoscope.dhasa.graha import vimsottari
    from jhora.horoscope.match.compatibility import Ashtakoota
    from jhora.panchanga import drik

AYANAMSA = "LAHIRI"
utils.set_language("en")

# Swiss Ephemeris keeps sid-mode and ephemeris path in *thread-local* state, and FastAPI
# runs sync endpoints in a thread pool. Every service entry point calls ensure_engine()
# so the worker thread it runs on is configured before any calculation.
_tls = threading.local()


def ensure_engine() -> None:
    if getattr(_tls, "ready", False):
        return
    swe.set_ephe_path(const._ephe_path)
    drik.set_ayanamsa_mode(AYANAMSA)
    _tls.ready = True


ensure_engine()

# Index 0..8 as used by PyJHora: Sun..Ketu
PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
NAKSHATRAS = list(utils.NAKSHATRA_LIST)  # 27, Ashwini..Revati
TITHIS = list(utils.TITHI_LIST)          # 30
YOGAS = list(utils.YOGAM_LIST)           # 27
KARANAS = list(utils.KARANA_LIST)        # 60
DAYS = list(utils.DAYS_LIST)             # Sunday..Saturday
PAKSHAS = list(utils.PAKSHA_LIST)        # Shukla, Krishna

__all__ = ["ensure_engine", "swe", "const", "utils", "charts", "dosha", "vimsottari", "Ashtakoota", "drik",
           "AYANAMSA", "PLANETS", "SIGNS", "NAKSHATRAS", "TITHIS", "YOGAS", "KARANAS", "DAYS", "PAKSHAS"]
