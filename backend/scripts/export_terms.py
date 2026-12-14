"""Export astrology term translations from PyJHora's language files to the frontend.

Writes frontend/src/i18n/terms/<lang>.json. Run from backend/ after changing LANGS:
    .\\.venv\\Scripts\\python scripts\\export_terms.py
"""
import json
import re
import sys
from importlib.util import find_spec
from pathlib import Path

LANGS = ["en", "hi", "ta"]

LANG_DIR = Path(find_spec("jhora").origin).parent / "lang"
OUT_DIR = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n" / "terms"

# output key -> (PyJHora list name, expected length; we keep the first N)
LISTS = {
    "planets": ("PLANET_NAMES", 9),
    "planetsShort": ("PLANET_SHORT_NAMES", 9),
    "signs": ("RAASI_LIST", 12),
    "signsShort": ("RAASI_SHORT_LIST", 12),
    "nakshatras": ("NAKSHATRA_LIST", 27),
    "tithis": ("TITHI_LIST", 30),
    "yogas": ("YOGAM_LIST", 27),
    "karanas": ("KARANA_LIST", 60),
    "days": ("DAYS_LIST", 7),
    "pakshas": ("PAKSHA_LIST", 2),
}

# English keeps the app's existing spellings and abbreviations.
EN_OVERRIDES = {
    "planets": ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"],
    "planetsShort": ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"],
    "signs": ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
              "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"],
    "signsShort": ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"],
}

# Astrological symbols (U+2600-U+26FF), the lagna symbol and variation selectors.
_SYMBOLS = re.compile(r"[☀-⛿ℒ︎️]")


def clean(s: str) -> str:
    return _SYMBOLS.sub("", s).strip()


def read_kv(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def export(lang: str) -> dict:
    lists = read_kv(LANG_DIR / f"list_values_{lang}.txt")
    terms: dict = {}
    for key, (src, n) in LISTS.items():
        values = [clean(v) for v in lists[src].split(",")]
        if len(values) < n or not all(values[:n]):
            sys.exit(f"{lang}: {src} has {len(values)} entries, need {n} non-empty")
        terms[key] = values[:n]
    if lang == "en":
        terms.update(EN_OVERRIDES)
    return terms


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        terms = export(lang)
        (OUT_DIR / f"{lang}.json").write_text(json.dumps(terms, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8", newline="\n")
        counts = ", ".join(f"{k}={len(v)}" for k, v in terms.items())
        print(f"{lang}: {counts}")


if __name__ == "__main__":
    main()
