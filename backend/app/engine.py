"""Single place where PyJHora is imported and configured.

PyJHora keeps the language in a module global, so it is set once here at import time.
The ayanamsa is chosen per request: see ensure_engine().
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

# Ayanamsas offered to users: popular in Indian practice and fully defined by a Swiss Ephemeris
# sid-mode constant. Left out: PyJHora's date-dependent models (SENTHIL, SUNDAR_SS, SIDM_USER), and
# the star-based TRUE_CITRA / TRUE_PUSHYA, for which swe.calc_ut of the true node (Rahu) raises
# "outside Moshier planet range" with the ephemeris files PyJHora ships.
AYANAMSAS = ("LAHIRI", "RAMAN", "KP", "YUKTESHWAR")
DEFAULT_AYANAMSA = "LAHIRI"
utils.set_language("en")

# Swiss Ephemeris keeps sid-mode and ephemeris path in *thread-local* state, and FastAPI
# runs sync endpoints in a thread pool. Every service entry point calls ensure_engine()
# so the worker thread it runs on is configured before any calculation.
# The sid-mode is set on swe directly, not via drik.set_ayanamsa_mode(), which also writes the
# process-wide const._DEFAULT_AYANAMSA_MODE and would let concurrent requests interfere.
_tls = threading.local()


def ensure_engine(ayanamsa: str = DEFAULT_AYANAMSA) -> None:
    if not getattr(_tls, "ready", False):
        swe.set_ephe_path(const._ephe_path)
        _tls.ready = True
    swe.set_sid_mode(const.available_ayanamsa_modes[ayanamsa])  # cheap; set every call


const._DEFAULT_AYANAMSA_MODE = DEFAULT_AYANAMSA  # PyJHora reads this in a few helpers; keep it consistent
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
           "AYANAMSAS", "DEFAULT_AYANAMSA", "PLANETS", "SIGNS", "NAKSHATRAS", "TITHIS", "YOGAS", "KARANAS", "DAYS", "PAKSHAS"]
