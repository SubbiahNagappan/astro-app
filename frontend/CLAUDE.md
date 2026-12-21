# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Frontend of a Vedic astrology app (birth chart, Panchang, marriage matching). React 19 + Vite + TypeScript + Tailwind v4, react-router-dom. The FastAPI backend (PyJHora + Swiss Ephemeris) lives in `../backend`; the repo-level `../README.md` documents the API and how to run both.

## Commands

```powershell
npm install
npm run dev      # http://localhost:5173; proxies /api -> http://127.0.0.1:8000 (backend must be running)
npm run build    # tsc -b && vite build — tsc is the type check
npm run lint     # oxlint (config in .oxlintrc.json)
```

There is no frontend test suite. Backend tests: `cd ../backend; .\.venv\Scripts\python -m pytest`.
Start the backend with `cd ../backend; .\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000`.

## Architecture

- `src/api.ts` — the only place that talks to the backend: response type definitions mirroring the FastAPI models, a `request<T>` wrapper that surfaces FastAPI's `detail` as the error message, and the `api` object. Keep these types in sync with backend changes.
- `src/pages/` — one page per route (`/chart`, `/panchang`, `/matching`, `/download/:token`, and the policy pages `/terms`, `/privacy`, `/refunds`, `/contact`), each owning its own fetch/busy/error state; routes are in `App.tsx`.
- `src/payments.ts` — paid PDF downloads: loads Razorpay Checkout, `payFor` (create order → Checkout → verify), the purchases remembered in `localStorage` keyed by `birthKey(birth)` (mirrors the backend's `birth_hash` fields), and `saveBlob`. When `/api/pricing` says payments are disabled, the PDF buttons download free as before. `components/BuyDialog.tsx` collects the e-mail and shows the price; prices shown are for display only, the server sets the amount.
- `src/components/` — `BirthForm` + `PlaceSearch` (offline city search via `/api/geo/search`, returns lat/long + IANA timezone), and `ChartSouth` / `ChartNorth` which render the API's `rasi`/`navamsa` grids (`string[][]` of English occupant names indexed by sign 0=Aries). South layout is fixed by sign; North is laid out relative to the ascendant sign.
- Styling uses Tailwind utilities plus a few shared component classes defined in `src/index.css` (`.card`, `.btn`, `.input`, `.label`, `table.data`).

### i18n (English, Hindi, Tamil)

The API returns English names **plus stable indexes and codes** (`planet_index`, `sign_index`, `nakshatra_index`, `verdict_code`, `dosha_codes`, ...). The frontend must translate from the indexes/codes, never from the English strings.

- `useI18n()` (from `src/i18n/index.ts`, provided by `LangProvider`) returns `t`, `tr`, `term`, and locale-aware date formatters. Language is persisted in `localStorage`.
- `t(key, vars)` — UI strings from `src/i18n/ui/<lang>.ts`, with `{var}` interpolation. `en.ts` is the reference and defines `UiKey`; other languages are typed `UiStrings`, so `tsc` fails if a key is missing.
- `tr(key, fallback)` — for keys built from API codes (e.g. `` tr(`verdict.${code}`, englishText) ``); falls back to the API's English text if the key doesn't exist.
- `term.*` — astrology terms by index from `src/i18n/terms/<lang>.json`. Note nakshatra/tithi/yoga/karana are **1-based** (like the API); planets/signs/days are 0-based. `term.gridShort(name)` maps English grid entries ("Sun", "Asc") to localized abbreviations.
- `terms/*.json` are **generated** from PyJHora's language files — don't hand-edit; regenerate with `cd ../backend; .\.venv\Scripts\python scripts\export_terms.py`.
- The birth chart PDFs are rendered by the backend (`POST /api/chart/pdf`, `../backend/app/services/pdf.py`). The page sends the raw UI strings it needs (`rawStrings(PDF_LABEL_PREFIXES)`, with the prefixes in `src/payments.ts`), and the backend fills the `{var}` placeholders and takes astrology terms from PyJHora (`app/services/terms.py`). A new label used in the PDF must match one of those prefixes.
- Adding a language: add its code to `LANGS` in `../backend/app/services/terms.py` and to the `lang` Literal in `ChartPdfInput` (`../backend/app/models.py`), and in `src/i18n/index.ts` (type `Lang`, `LANGS`, `UI`, `TERMS`), rerun the export, and add `ui/<code>.ts`.
- Hindi/Tamil UI text is a machine-assisted draft pending native-speaker review.

## Domain notes

- Sidereal zodiac. Ayanamsa is Lahiri by default; the birth chart can choose from `AYANAMSAS` (`src/api.ts`, mirroring `backend/app/engine.py`). Panchang and matching always use Lahiri. `timezone` sent to the API is an IANA name; the backend computes the historical UTC offset per date.
- Dates are `YYYY-MM-DD`, times `HH:MM`.
- PyJHora and Swiss Ephemeris are AGPL-3.0 — relevant if discussing public deployment.
