# Jyotish – Vedic astrology web app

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
| GET | `/api/pricing` | `{enabled, currency, basic, detailed, key_id, seller_name}`; prices in paise |
| POST | `/api/orders` | `{birth, level, email, lang, style, labels, upgrade_of?}` → creates a Razorpay order; price is set server-side (upgrade from a paid basic order of the same chart = the difference) |
| POST | `/api/orders/verify` | `{rzp_order_id, rzp_payment_id, rzp_signature}` from Checkout → marks the order paid and e-mails the PDF |
| GET | `/api/orders/{token}` | Order status, level, birth details and expiry (used by the `/download/<token>` page) |
| POST | `/api/webhooks/razorpay` | Razorpay webhook (`order.paid`, `payment.captured`), signed with `RAZORPAY_WEBHOOK_SECRET` |
| GET | `/api/panchang?date=&latitude=&longitude=&timezone=` | Tithi, nakshatra, yoga, karana with end times; kalams |
| POST | `/api/match` | `{boy, girl, method}`; each person is birth details or `{nakshatra, pada}` |

## Paid PDF downloads
The on-screen chart is free; PDFs can be sold through Razorpay. There is no login: the buyer gives an e-mail, pays in
Razorpay Checkout, and gets the PDF by e-mail plus a `/download/<token>` link that works for `ORDER_VALID_DAYS`.
With payments enabled, `/api/chart/pdf` needs the order `token` and returns 402 without one, 403 if the order doesn't
cover that chart or level. A purchase is tied to the chart's birth details (name, gender, date, time, place, ayanamsa);
style and language can change.

- Settings come from `backend/.env` (copy `backend/.env.example`, which documents each one; never commit `.env`).
- With `PAYMENTS_ENABLED=false`, the default, `/api/chart/pdf` returns 403 unless `PDF_FREE=true` (for local
  development). `PDF_FREE` is ignored when payments are on.
- The PDF buttons are hidden in the UI until `SHOW_PDF_DOWNLOADS` in `frontend/src/pages/BirthChart.tsx` is `true`.
- Razorpay needs API keys and a webhook to `https://<host>/api/webhooks/razorpay` for `order.paid` and
  `payment.captured`. Test and Live mode have separate keys and webhooks. Set Payment Capture to **Automatic**.
- Without `SMTP_HOST` no e-mail is sent.
- Orders are kept in SQLite at `DB_PATH` (git-ignored).

## Deploy (Docker)
`docker-compose.yml` runs two containers: `api` (FastAPI, `backend/Dockerfile`) and `web` (Caddy,
`deploy/web.Dockerfile`), which serves the built frontend, proxies `/api` to the backend, and gets HTTPS certificates
from Let's Encrypt automatically. The orders DB lives in `backend/data/` on the host, so rebuilds keep it.

On a Linux server with Docker (2 GB of RAM or swap for the build) and ports 80 and 443 open:
```sh
git clone https://github.com/SubbiahNagappan/astro-app.git && cd astro-app
cp backend/.env.example backend/.env                            # then edit; set PUBLIC_BASE_URL
echo 'SITE_ADDRESS=example.com, www.example.com' > .env         # leave out to serve plain HTTP on port 80
docker compose up -d --build
```
Point the domain's DNS records at the server first. `GET /health` returns `{"status":"ok"}`.
`deploy/backup.sh` backs up the orders DB. To update: `git pull && docker compose up -d --build`.

## Languages
English, Hindi and Tamil, chosen from the header (saved in the browser). The API keeps returning English names
plus stable indexes and codes (`planet_index`, `verdict_code`, ...), and the frontend translates them.
- Astrology terms (planets, signs, nakshatras, tithis, ...) are generated from PyJHora's language files:
  `cd backend; .\.venv\Scripts\python scripts\export_terms.py` writes `frontend/src/i18n/terms/<lang>.json`.
- UI strings are in `frontend/src/i18n/ui/<lang>.ts`; `en.ts` is the reference and `tsc` fails if a key is missing.
- To add a language (PyJHora has 22): add its code to `LANGS` in `export_terms.py` and in `frontend/src/i18n/index.ts`,
  rerun the export, and add `ui/<code>.ts`.
- The Hindi and Tamil UI text is machine-assisted; corrections are welcome.

## Notes
- `timezone` is an IANA name (e.g. `Asia/Kolkata`); the UTC offset, including historical DST, is worked out per date.
- Swiss Ephemeris settings are thread-local, so `app/engine.py:ensure_engine()` configures each worker thread.
  Every service entry point must call it.
- Sunrise follows the traditional Hindu convention (centre of the disc, no refraction), which is PyJHora's default. It is a few minutes
  later than Drik Panchang, which uses the upper limb plus refraction.

## License
[AGPL-3.0](LICENSE). The app is built on PyJHora and Swiss Ephemeris, which are also AGPL-3.0. If you run a modified
version as a public service, you must offer its users the source code. The bundled Noto fonts are under the
[SIL Open Font License](backend/app/assets/fonts/OFL.txt).
