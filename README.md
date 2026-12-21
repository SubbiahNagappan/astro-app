# Jyotish – Vedic astrology web app (MVP)

Birth chart (Rasi/Navamsa, planets, Vimshottari dasha, Manglik), daily Panchang, and marriage
matching (Ashtakoota 36-guna and Dasa Porutham). Sidereal zodiac; Lahiri ayanamsa by default, with Raman, KP (Krishnamurti) and Sri Yukteswar selectable for the birth chart (`"ayanamsa"` in the `/api/chart` body).

- **backend/**: FastAPI on [PyJHora](https://github.com/naturalstupid/PyJHora) + Swiss Ephemeris
- **frontend/**: React + Vite + TypeScript + Tailwind

## Run

Requires Python 3.12 (pyswisseph has no wheels; building it needs MSVC Build Tools on Windows) and Node 20+.

```powershell
# backend (http://127.0.0.1:8000, Swagger UI at /docs)
cd backend
py -V:3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000

# frontend (http://localhost:5173, proxies /api to the backend)
cd frontend
npm install
npm run dev
```

Tests: `cd backend; .\.venv\Scripts\python -m pytest`

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/geo/search?q=` | Offline city search (GeoNames DB bundled with PyJHora) |
| POST | `/api/chart` | `{name?, gender?, date, time, latitude, longitude, timezone}` → birth details (lagna, rasi, star/pada, vedic + civil day, tithi, yoga, karana at birth, sunrise/sunset), chart, dasha, Manglik |
| POST | `/api/chart/pdf` | `{birth, level: basic\|detailed, style: south\|north, lang: en\|hi\|ta, labels}` → PDF download. Basic = birth details, Rasi/Navamsa, first-dasa balance, planet positions; detailed adds KP lords, Bhava, D2/D3/D4/D7/D10/D12/D60 and the full Vimshottari. `labels` are the frontend's translated UI strings. Rendered with fpdf2 + HarfBuzz using bundled Noto fonts (OFL, `backend/app/assets/fonts`) |
| GET | `/api/panchang?date=&latitude=&longitude=&timezone=` | Tithi, nakshatra, yoga, karana with end times; kalams |
| POST | `/api/match` | `{boy, girl, method}`; each person is birth details or `{nakshatra, pada}` |

## Languages
English, Hindi and Tamil, chosen from the header (saved in the browser). The API keeps returning English names
plus stable indexes and codes (`planet_index`, `verdict_code`, ...), and the frontend translates them.
- Astrology terms (planets, signs, nakshatras, tithis, ...) are generated from PyJHora's language files:
  `cd backend; .\.venv\Scripts\python scripts\export_terms.py` writes `frontend/src/i18n/terms/<lang>.json`.
- UI strings are in `frontend/src/i18n/ui/<lang>.ts`; `en.ts` is the reference and `tsc` fails if a key is missing.
- To add a language (PyJHora has 22): add its code to `LANGS` in `export_terms.py` and in `frontend/src/i18n/index.ts`,
  rerun the export, and add `ui/<code>.ts`.
- The Hindi and Tamil UI text is a machine-assisted draft; have a native speaker review it before a public release.

## Notes
- `timezone` is an IANA name (e.g. `Asia/Kolkata`); the UTC offset, including historical DST, is worked out per date.
- Swiss Ephemeris settings are thread-local, so `app/engine.py:ensure_engine()` configures each worker thread.
  Every service entry point must call it.
- Sunrise follows the traditional Hindu convention (centre of the disc, no refraction), which is PyJHora's default. It is a few minutes
  later than Drik Panchang, which uses the upper limb plus refraction.
- **License:** PyJHora and Swiss Ephemeris are AGPL-3.0. A public deployment must publish its source code, unless a
  commercial Swiss Ephemeris license is bought.
