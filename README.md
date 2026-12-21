# TripMind AI

> **Plan trips that actually fit in real life.**  
> Zero-cost, portfolio-grade AI travel planning platform pairing creative itineraries with a **deterministic Travel Reality Checker**, **honest INR budget estimates**, **patch-based AI editing**, **live Open-Meteo weather adaptation**, and **interactive OpenStreetMap routing**.

![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)
![Cost](https://img.shields.io/badge/Running%20Cost-%E2%82%B90-emerald)

## Screenshots

| Landing & Hero | Trip Details & Map | Reality Check & Budget |
| --- | --- | --- |
| _Replace with `docs/screenshots/landing.png`_ | _Replace with `docs/screenshots/details.png`_ | _Replace with `docs/screenshots/budget.png`_ |

## Why TripMind AI?

Most AI travel wrappers blindly dump 10 stops across a city in one day and invent fake hotel prices. **TripMind AI** separates creative AI suggestions from deterministic engineering:

- **Travel Reality Checker (`0–100` score):** Deterministically flags insufficient travel times, operating hours outside `08:00–21:00`, excessive daily distance, too many stops for the selected pace, and route backtracking (with one-click route optimization).
- **Generate → Check → Repair Loop:** If the Reality Checker catches errors, the backend sends the exact issues back to the LLM for one revision and re-checks honestly.
- **Honest INR Budget Estimator + Optimizer:** Computes accommodation, food, intercity transit, local transport, activities, and an 8% buffer — every price is clearly labelled `estimate` with transparent assumptions and saving ideas.
- **AI Travel Companion (`POST /api/trips/{id}/modify`):** Natural-language edits produce validated **add / remove / move / replace** patches applied deterministically — no full regeneration, with instant diff and version history.
- **Live Free Data Sources:** Open-Meteo weather forecasts (+ rainy/heat-day indoor adaptation), Nominatim geocoding, and Overpass POIs with caching and throttling.
- **Zero-Key Mock Mode + Optional Real AI:** Works out of the box with no API keys (`LLM_PROVIDER=mock`), or plug in **Google Gemini free tier** (`LLM_PROVIDER=gemini`) or local **Ollama** (`LLM_PROVIDER=ollama`). Handles HTTP 429 with retry/backoff and visible fallback banner.
- **Standout Extras:** Shareable read-only trip links, weather-aware packing checklist, side-by-side trip comparison, live budget slider, PDF export, PWA offline shell, demo seed mode, and 20-trip evaluation script.

## Tech Stack

- **Backend:** Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, SQLite (PostgreSQL-compatible via `DATABASE_URL`), PyJWT, bcrypt, slowapi, httpx
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Leaflet + OpenStreetMap, Recharts, jsPDF
- **External Free APIs:** Open-Meteo (weather), Nominatim & Overpass (OSM geocoding/POIs), Google Gemini free tier (optional), Ollama (optional local LLM)
- **Quality & DevOps:** Pytest + Coverage (**90% on services**), Vitest + React Testing Library, Ruff, Docker Compose, GitHub Actions CI

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for Mermaid diagrams covering:
1. System architecture (`routes → services → AI/data layers`)
2. Itinerary generation & repair loop flow
3. Database ER diagram (`users`, `trips`, `trip_versions`)

API contract exported to [`docs/openapi.json`](docs/openapi.json).

## Quickstart (Local, Zero Cost)

### 1. Backend
```powershell
cd backend
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
_(First-time setup: `py -m venv backend\.venv` then `backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt`.)_

### 2. Frontend
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open **http://localhost:5173** and backend docs at **http://localhost:8000/docs**.

### 3. Instant Recruiter Demo Seed (Optional)
```powershell
cd backend
.venv\Scripts\python.exe -m scripts.seed_demo
```
Log in with `demo@tripmind.ai` / `DemoPass123!`.

## Environment Variables

Copy `.env.example` to `.env` (never commit `.env`). Key variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `backend/tripmind.db` | Switch to PostgreSQL by changing only this URL |
| `JWT_SECRET_KEY` | dev placeholder | **Change to a random 48-byte string in production** |
| `LLM_PROVIDER` | `mock` | `mock` \| `gemini` \| `ollama` (auto-enables `gemini` if `GEMINI_API_KEY` is set) |
| `GEMINI_API_KEY` | empty | Google Gemini API key (backend only — never expose in frontend) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Configurable Gemini model |
| `OSRM_BASE_URL` | `https://router.project-osrm.org` | OSRM road routing endpoint (self-host for heavy traffic) |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed origins |
| `VITE_API_URL` | `http://localhost:8000` | Frontend API base URL |

See [`docs/API_INTEGRATIONS.md`](docs/API_INTEGRATIONS.md) for provider licensing, rate limits, fallback states, and setup steps.

## Testing & Evaluation

```powershell
# Mocked backend unit + integration tests + coverage (29 passed, 89% coverage on app/services)
cd backend && .venv\Scripts\python.exe -m pytest --cov=app/services --cov-report=term-missing

# Separate LIVE external API tests (Open-Meteo, Nominatim, OSRM, Overpass, optional Gemini)
cd backend && .venv\Scripts\python.exe -m pytest -m live -v

# 20-trip deterministic evaluation benchmark
cd backend && .venv\Scripts\python.exe -m scripts.eval_trips

# Backend lint
cd backend && .venv\Scripts\ruff.exe check app tests scripts

# Frontend tests & build
cd frontend && npm.cmd test && npm.cmd run build
```

## Honest Limitations

- All prices are **heuristic INR estimates**, not live hotel/flight quotes.
- Mock mode uses `[MOCK]` placeholders so the app runs offline with zero keys; connect Gemini or Ollama for real place descriptions.
- Open-Meteo forecasts cover up to **16 days ahead**; trips further out clearly show weather as unavailable.
- Local travel-time checks use straight-line haversine × 1.3 road detour factor (not live traffic).
- Dockerfiles are provided and linted, but untested locally because Docker Desktop is not installed on the build machine.

## Roadmap

See [`docs/ROADMAP.md`](docs/ROADMAP.md).
