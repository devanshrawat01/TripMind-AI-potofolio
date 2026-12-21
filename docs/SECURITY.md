# Security Pass & Audit Report — TripMind AI

Date: 2026-12-21

## Implemented Security Controls

| Control | Implementation |
| --- | --- |
| **Secrets management** | Zero API keys in frontend code or git. All secrets via backend env vars (`.env` gitignored; `.env.example` committed). |
| **Password hashing** | `bcrypt` with per-user random salt (`rounds=12`) via `app/security.py`. |
| **Authentication & authorization** | Signed HS256 JWT (`PyJWT`); strict ownership checks (`trip.user_id == current_user.id`) on every read/edit/duplicate/delete/modify/adapt/optimize/share route returning `403 Forbidden` on mismatch. |
| **CORS restriction** | Locked to `CORS_ORIGINS` env list (not `*`). |
| **Rate limiting** | `slowapi` enabled in production/dev (default `60/min`, stricter `20/min` on `/api/auth/*`). |
| **Input validation & limits** | Strict Pydantic v2 validation on lengths, dates (max 14 days), travelers (1–20), budget, coordinates, and `HH:MM` time formats. |
| **HTTP security headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` on both FastAPI responses and Nginx config. |
| **Safe error handling & logging** | Consistent JSON error envelopes without stack traces; structured JSON logger redacts common secret token patterns (`password=`, `api_key=`, `token=`). |
| **SQL injection protection** | Parameterized SQLAlchemy 2.x ORM queries everywhere (zero raw string SQL interpolation). |
| **Public share tokens** | Unguessable 18-byte URL-safe tokens (`secrets.token_urlsafe(18)`) scoped to read-only public output. |

## Dependency Audit Results

### 1. Backend (`ruff` + `pip-audit`)
- **`ruff check app tests scripts`:** ✅ **All checks passed** (2 import-order issues auto-fixed).
- **`pip-audit -r backend/requirements.txt`:** ⚠️ **Unverified locally.** `pip-audit.exe` was blocked by Windows Smart App Control policy, and `python -m pip_audit` timed out fetching advisories in this environment. Recommended action: run `pip-audit -r backend/requirements.txt` inside Linux/Docker or add as a CI step once deployed.

### 2. Frontend (`npm audit --omit=dev`)
Executed against `frontend/package-lock.json` on 2026-12-21. **5 vulnerabilities reported (1 moderate, 3 high, 1 critical)** — both require **breaking major upgrades** (`npm audit fix --force`):
1. **`dompurify <=3.4.18` (via `jspdf <=4.2.0` / `jspdf-autotable`)** — High/Critical advisories for HTML sanitization bypass.
   - *Practical risk in TripMind AI:* Low-to-moderate today because we pass plain text/numbers (no untrusted user HTML) to `jsPDF` `autoTable`, **but should still be upgraded**.
   - *Remediation:* Upgrade to `jspdf@4.x` + latest `jspdf-autotable` and re-test PDF export.
2. **`react-router` (via `react-router-dom@6.28.0`)** — High advisories (open redirect via backslash/tab, SSR deserialization, ReDoS).
   - *Practical risk in TripMind AI:* Low today because we use client-side SPA routing (no SSR hydration) and internal static routes only.
   - *Remediation:* Upgrade to `react-router-dom@7.x` in a dedicated PR and re-run Vitest + build.

## Pre-Production Checklist
- [ ] Replace default `JWT_SECRET_KEY` with `secrets.token_urlsafe(48)`.
- [ ] Set `CORS_ORIGINS` strictly to your deployed frontend HTTPS origin.
- [ ] Switch `DATABASE_URL` to managed PostgreSQL (Neon/Supabase) for persistent storage.
- [ ] Upgrade `jspdf` and `react-router-dom` majors when scheduling dependency maintenance.
