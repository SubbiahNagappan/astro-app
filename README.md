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
| GET | `/api/pricing` | `{enabled, currency, basic, detailed, key_id, seller_name}`; prices in paise |
| POST | `/api/orders` | `{birth, level, email, lang, style, labels, upgrade_of?}` → creates a Razorpay order; price is set server-side (upgrade from a paid basic order of the same chart = the difference) |
| POST | `/api/orders/verify` | `{rzp_order_id, rzp_payment_id, rzp_signature}` from Checkout → marks the order paid and e-mails the PDF |
| GET | `/api/orders/{token}` | Order status, level, birth details and expiry (used by the `/download/<token>` page) |
| POST | `/api/webhooks/razorpay` | Razorpay webhook (`order.paid`, `payment.captured`), signed with `RAZORPAY_WEBHOOK_SECRET` |
| GET | `/api/panchang?date=&latitude=&longitude=&timezone=` | Tithi, nakshatra, yoga, karana with end times; kalams |
| POST | `/api/match` | `{boy, girl, method}`; each person is birth details or `{nakshatra, pada}` |

## Paid PDF downloads
The on-screen chart is free; the PDFs cost ₹99 (basic) and ₹249 (detailed), and a basic buyer can upgrade for the
difference. There is no login: the buyer gives an e-mail, pays in Razorpay Checkout, and gets the PDF plus an e-mail with
the PDF attached and a `/download/<token>` link that works for `ORDER_VALID_DAYS` (30). With payments enabled,
`/api/chart/pdf` needs the order `token` and returns 402 without one, 403 if the order doesn't cover that chart or level.
A purchase is tied to the chart's birth details (name, gender, date, time, place, ayanamsa); style and language can change.

- Settings come from `backend/.env` (copy `backend/.env.example`). With `PAYMENTS_ENABLED=false`, the default, `/api/chart/pdf`
  returns 403 unless `PDF_FREE=true` (for local development). `PDF_FREE` is ignored when payments are on.
- Razorpay: create test keys in the dashboard (Account & Settings → API Keys) and put them in `RAZORPAY_KEY_ID`/`SECRET`.
  Add a webhook to `https://<host>/api/webhooks/razorpay` for `order.paid` and `payment.captured` with a secret in
  `RAZORPAY_WEBHOOK_SECRET`. The webhook covers buyers who close the tab before Checkout returns. Locally, expose the
  backend with `ngrok http 8000`. Test payments: UPI `success@razorpay` or Razorpay's test cards.
- UPI: Checkout lists UPI first (`config.display` in `frontend/src/payments.ts`); cards, netbanking and wallets follow.
  In the dashboard set Account & Settings → Payment Capture to **Automatic**, or UPI payments stay "authorized" and
  are auto-refunded. In test mode use the UPI ID flow (`success@razorpay` / `failure@razorpay`); the test QR can't be
  paid from a real UPI app.
- Test and Live mode have separate keys **and separate webhooks** (each with its own secret). `GET /api/pricing`
  shows the `key_id` in use (`rzp_test_` vs `rzp_live_`).
- Before going live: once KYC is approved, deploy with live keys, set `PRICE_BASIC_PAISE=100` (₹1), pay with your own
  UPI app (QR/intent on mobile and UPI ID), check the PDF, e-mail, `paid` order and webhook log, then refund it in the
  dashboard and restore the prices.
- E-mail: any SMTP server (`SMTP_HOST`, port 587 STARTTLS or 465 SSL, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`);
  `PUBLIC_BASE_URL` is the frontend URL used in the link. Without `SMTP_HOST` no e-mail is sent.
- GST: prices are GST-inclusive. Set `SELLER_GSTIN` once registered and receipts show the GSTIN and the 18% breakdown;
  otherwise they say no GST is charged.
- Orders are kept in SQLite at `DB_PATH` (`backend/data/orders.db`, git-ignored). Back it up in production.
- Razorpay requires Terms, Privacy, Refund and Contact pages: `frontend/src/pages/Policies.tsx` has placeholder text
  and contact details to replace before going live.

## Deploy (AWS Lightsail + Docker)
One small server runs two containers (`docker-compose.yml`): `api` (FastAPI, `backend/Dockerfile`) and `web`
(Caddy, `deploy/web.Dockerfile`), which serves the built frontend, proxies `/api` to the backend, and gets HTTPS
certificates from Let's Encrypt automatically. The orders DB lives in `backend/data/` on the host, so rebuilds keep it.

1. **Create the instance**: Lightsail → Create instance → region Mumbai (`ap-south-1`) → Linux/Unix → OS only →
   Ubuntu 24.04 LTS → the 512 MB RAM plan is enough to run it (the API uses ~120 MB, Caddy ~30 MB), but the swap
   file below is **required**: the first `docker compose up --build` (npm build + compiling pyswisseph) needs more
   than 512 MB. Move to the 1 GB plan if `docker stats` shows memory near the limit under real traffic.
2. **Networking tab**: create a **static IP** and attach it. In IPv4 Firewall, add HTTPS (443); SSH (22) and HTTP (80) are open by default.
3. **Connect** (browser SSH button, or `ssh -i <key>.pem ubuntu@<static-ip>`), then:
   ```sh
   sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker ubuntu   # log out and back in
   git clone https://github.com/SubbiahNagappan/astro-app.git && cd astro-app
   cp backend/.env.example backend/.env && nano backend/.env     # see below
   docker compose up -d --build                                  # first build takes several minutes
   ```
   Open `http://<static-ip>/`; `curl http://<static-ip>/health` should return `{"status":"ok"}`.
4. **Domain + HTTPS**: at your registrar add `A` records for `@` and `www` pointing to the static IP. When they resolve
   (`nslookup <domain>`), create `.env` next to `docker-compose.yml` with `SITE_ADDRESS=example.in, www.example.in`
   and run `docker compose up -d`. Caddy gets the certificates and redirects HTTP to HTTPS.
   **Cloudflare DNS** (seyonastrology.com): create both records as **DNS only** (grey cloud) so Let's Encrypt reaches
   Caddy directly, and wait for `docker compose logs web` to show "certificate obtained successfully" for both names.
   To use the Cloudflare proxy (orange cloud) afterwards, first set SSL/TLS mode to **Full (strict)**, then switch
   the records to Proxied. Never use "Flexible": Caddy's HTTP→HTTPS redirect then loops ("too many redirects").
   Renewals still work through the proxy (HTTP-01 on port 80); if one ever fails, switch back to grey while it renews.
5. **`backend/.env` on the server** (never committed): `PUBLIC_BASE_URL=https://<domain>`; keep `PAYMENTS_ENABLED=false`
   and `PDF_FREE=false` for the free preview (no PDFs). For paid PDFs later: Razorpay keys, webhook `https://<domain>/api/webhooks/razorpay`, SMTP
   settings (see "Paid PDF downloads"). After editing it: `docker compose up -d`.
6. **Backups**: `crontab -e` and add
   `15 3 * * * cd /home/ubuntu/astro-app && sh deploy/backup.sh >> backups/backup.log 2>&1`
   (keeps 14 daily copies of the orders DB in `backups/`). Also turn on automatic snapshots on the instance's Snapshots tab.

**Update** after pushing to GitHub: `cd astro-app && git pull && docker compose up -d --build`.
**Logs**: `docker compose logs -f api` (or `web`). **Status**: `docker compose ps`; memory: `docker stats`.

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
