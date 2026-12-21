# TripMind AI — Phase 1 Complete Codebase Audit

**Audit Date:** 2026-12-21  
**Auditor Role:** Senior Full-Stack Architect, AI Engineer & Security Engineer  
**Environment:** Windows, Python 3.14.2 (`backend/.venv`), Node v26.15.1, no `.env` file present, `GEMINI_API_KEY` / `LLM_API_KEY` not configured.

---

## 1. Feature Classification Matrix

| Feature / Subsystem | Status Before Upgrade | Key Audit Findings |
| --- | --- | --- |
| **Database (`users`, `trips`, `trip_versions`)** | **1. Fully implemented and verified** (with 1 path bug) | Real SQLAlchemy 2.x + Alembic (`0001_initial`) SQLite persistence; however default `DATABASE_URL=sqlite:///./tripmind.db` is CWD-relative and created a stray root `tripmind.db` when uvicorn launched from repo root instead of `backend/`. |
| **Authentication (Register, Login, `/me`)** | **1. Fully implemented and verified** | Real `bcrypt` password hashing (`rounds=12`) and `PyJWT` HS256 tokens; strict ownership checks (`403`) on all trip routes. No dummy auth. |
| **Trip CRUD, Duplicate, Delete, Versioning** | **1. Fully implemented and verified** | Real DB persistence with `trip_versions` snapshots and pagination. Missing explicit `SQLAlchemyError` → `503` handler in `errors.py`. |
| **Public Share Links & Side-by-Side Compare** | **1. Fully implemented and verified** | Random 18-byte URL-safe `share_token`, read-only public endpoint, deterministic comparison logic. |
| **Travel Reality Checker** | **1. Fully implemented and verified** (honesty upgrade needed) | Deterministic time-window, activity-count, travel-gap, daily distance, and backtracking checks. Uses haversine × 1.3 detour factor — must explicitly note that distance is an estimate when OSRM road data isn't used. |
| **INR Budget Estimator & Optimizer** | **1. Fully implemented and verified** | Deterministic heuristics labelled `estimate` with transparent assumptions and savings math. Never presented as live quotes. |
| **Open-Meteo Weather Integration** | **2. Implemented but not verified** (live HTTP 200 confirmed during audit, **partial fields**) | `OpenMeteoClient` makes real HTTP calls (zero key) and caches responses, but **lacks** current weather, daily wind speed, `last_updated` timestamp, `forecast_type` (`current`/`forecast`/`unavailable`), and modern `weather_code` field name. |
| **Nominatim Geocoding** | **2. Implemented but not verified** (live HTTP 200 confirmed during audit, **partial**) | Real Nominatim HTTP calls with `User-Agent`, throttling (`1.1s`), and caching. **Missing** multi-candidate ambiguous place search endpoint (`/api/discovery/geocode?q=...`) and coordinate validation helper. |
| **Overpass OSM POIs** | **2. Implemented but not verified** | Real Overpass API query with caching and `source: "verified"` tagging. Needs live test verification (public Overpass can rate-limit/timeout). |
| **Gemini AI Integration** | **3. Partially implemented** (**BLOCKED for live test — no API key**) | `GeminiLLMClient` exists behind `LLMClient` interface with HTTP 429 retry/backoff, **BUT** defaults to older `gemini-2.0-flash`, lacks `GEMINI_API_KEY` / `GEMINI_MODEL` env support, lacks structured `responseSchema`, doesn't separate invalid-key (`400/401/403`) errors cleanly, and lacks `generation_status: "ai" | "mock" | "fallback"` clarity. |
| **Ollama Local AI Integration** | **3. Partially implemented** | Calls local `/api/generate` with `format: "json"`, tested only with fake transport (no Ollama server installed locally). |
| **Itinerary Generation Orchestration** | **4. Mocked by default** | Defaults to `MockLLMClient` (`[MOCK]` placeholders) because no `.env` or `GEMINI_API_KEY` exists. Silently uses `CITY_COORDS` dictionary in `discovery.py` when geocoding fails — must flag `coordinates_source` clearly. |
| **AI Travel Companion (`POST /api/trips/{id}/modify`)** | **3. Partially implemented (mocked by default)** | Deterministic patch engine (`add/remove/move/replace` + diff + DB version) is real; LLM patch generator runs in mock mode unless Gemini/Ollama key is configured. |
| **Hidden Gems & Alternative Destinations** | **3. Partially implemented** | Separates verified OSM POIs from AI-suggested items, but AI half runs in mock mode without API key. |
| **OSRM Real Road Routing & GeoJSON Geometry** | **5. Missing completely** | **MAJOR GAP:** No OSRM client, no road-routing endpoint, no real GeoJSON route geometry, no actual driving distance/duration. `RouteMap.tsx` currently draws straight dashed lines between stops. |
| **Packing Checklist** | **1. Fully implemented and verified** (client checkbox state in `localStorage`) | Backend generates checklist deterministically from weather & activity categories; checked state persists locally in browser. |
| **PDF Export (`jsPDF`)** | **2. Implemented, not browser-E2E verified** | Client-side `jsPDF` + `autoTable` builds fine; `npm audit` flags `dompurify` transitive advisory (low risk here since plain text only, documented). |
| **Security & Logging** | **3. Partially implemented** | Good baseline (bcrypt, JWT, CORS, slowapi, headers), **BUT** `logging_config.py` doesn't redact Google API key patterns (`AIza...`) or `Bearer ` JWT tokens; `config.py` doesn't warn on default `JWT_SECRET_KEY` when `APP_ENV=production`; `errors.py` doesn't map `SQLAlchemyError` to clean `503`. |

---

## 2. Hardcoded / Mocked / Placeholder Items Found
1. `backend/app/ai/mock.py`: `CITY_COORDS` static coordinate map, `SLOT_TEMPLATES`, `MockLLMClient` generating `[MOCK]` activities, mock companion patches, and mock hidden gems/alternatives.
2. `backend/app/services/adaptation.py`: Static `INDOOR_ALTERNATIVES` list used for weather swaps (honestly tagged `ai_suggested`).
3. `backend/app/services/geo.py`: `estimate_travel_minutes()` uses haversine straight-line distance × `1.3` detour factor (never road routing).
4. `frontend/src/components/RouteMap.tsx`: Draws straight dashed `L.polyline` between coordinates instead of real OSRM road geometry.
5. `backend/app/services/discovery.py`: Falls back to `mock._base_coords(destination)` when Nominatim fails (correctly marks `source: "ai_suggested"`, but UI didn't surface coordinate fallback note).

---

## 3. Incremental Production Upgrade Plan
1. **Config & Security Hardening (Phases 2, 5, 6, 7):**
   - Support `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`), `GEOCODING_PROVIDER`, `GEOCODING_API_KEY`, `WEATHER_API_KEY` (optional), `OSRM_BASE_URL` while keeping `LLM_API_KEY`/`LLM_MODEL` backwards-compatible.
   - Fix default SQLite path to anchor to `backend/tripmind.db` (preventing split DB files).
   - Add `SQLAlchemyError` handler (`503 DATABASE_ERROR`) and stronger log redaction (`AIza...`, `Bearer ...`).
   - Add production warning when default `JWT_SECRET_KEY` is active.
2. **Real Gemini AI Upgrade (Phase 2):**
   - Upgrade `GeminiLLMClient` with `generationConfig.responseSchema` structured JSON enforcement, explicit invalid-key classification (no pointless retries on 401/403), bounded exponential backoff on 429/5xx, and timeouts.
   - Add optional `accommodation_preference`, `transport_preference` on `TripRequest` and optional `suggested_location`, `meal_suggestion`, `accommodation_suggestion`, `travel_suggestion` on `Activity`/`DayPlan` (100% backwards-compatible).
   - Add explicit `generation_status: "ai" | "mock" | "fallback"` and `coordinates_source` flags.
3. **Real Geocoding & OSRM Road Routing (Phase 3):**
   - Add `GET /api/discovery/geocode?q=...` returning ambiguous multi-candidate validated coordinates + OSM attribution.
   - Add `backend/app/services/routing.py` (`OSRMClient` + interface + TTL cache + strict validation + graceful unavailable/error state).
   - Add `GET /api/trips/{id}/route?day_number=N` and `POST /api/trips/route` returning real GeoJSON `LineString`, road distance (km), driving duration (minutes), `distance_type: "road" | "unavailable"`, and explicit fallback state.
   - Upgrade `RouteMap.tsx` to render genuine OSRM GeoJSON road geometry and show clear badge: `"Real road route (OSRM)"` vs `"Road route unavailable — showing estimated straight connector"`.
4. **Real Weather Integration Upgrade (Phase 4):**
   - Upgrade `OpenMeteoClient` to fetch `current` weather + daily `weather_code`, `temperature_2m_max`, `temperature_2m_min`, `precipitation_probability_max`, `wind_speed_10m_max`, add `last_updated` UTC timestamp, `status`, and `forecast_type`.
   - Upgrade `WeatherStrip.tsx` to display current weather, wind speed, last-updated time, and explicit forecast availability labels.
5. **Separated Testing & Live Verification (Phase 8):**
   - Keep mocked unit & integration tests passing cleanly.
   - Add `backend/tests/test_live_apis.py` (`@pytest.mark.live`) and run it against real Open-Meteo, Nominatim, Overpass, and OSRM (and Gemini if key exists).
   - Run an end-to-end live flow against a real running `uvicorn` backend verifying persistence across restarts!
6. **Env & Documentation (Phase 9):**
   - Update `.env.example`, `README.md`, and add `docs/API_INTEGRATIONS.md`.
