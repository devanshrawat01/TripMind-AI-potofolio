# Learning Notes (Simple Hinglish)

Har phase ke baad yahan short notes add hote hain: kya banaya aur kaunse core software engineering concepts use hue.

---
## Step 0: Foundation (Schemas, Geo, Reality Checker, Budget, Mock AI)
- **Kya banaya:** FastAPI backend ka core engine — `schemas.py`, `geo.py`, `reality_checker.py`, `budget.py`, `MockLLMClient`, `planner.py`, aur 4 starter endpoints (`/api/health`, `/api/trips/generate`, `/api/trips/check`, `/api/trips/budget`).
- **Concepts seekhe:**
  - **Pydantic schemas:** Input/output data ko strictly validate karne ke liye (jaise `end_date >= start_date`, time format `HH:MM`).
  - **Deterministic logic vs AI:** Budget maths, haversine distance, aur route optimization normal Python code se kiya kyunki AI calculations me galti kar sakta hai.
  - **Interface / Abstract Base Class (`LLMClient`):** Isse Mock, Gemini aur Ollama ko bina business logic tode swap kar sakte hain.
  - **Mock mode:** Bina API key ya paisa kharch kiye poora app test karna.

## Phase A: Backend Hardening & Database
- **Kya banaya:** SQLAlchemy 2.x models (`User`, `Trip`, `TripVersion`), Alembic migrations, typed `Settings` class (`config.py`), structured JSON logger (`logging_config.py`), consistent global JSON error handler (`errors.py`), aur `slowapi` rate limiter (`limiter.py`).
- **Concepts seekhe:**
  - **ORM (Object Relational Mapping):** Python classes ko database tables me map karna — raw SQL likhne ke bajay safe Python queries.
  - **Alembic migrations:** Database schema changes ka Git-jaisa version control (`upgrade head`).
  - **Environment-based config (`pydantic-settings`):** Sirf `DATABASE_URL` badal ke SQLite se PostgreSQL pe shift ho sakte hain.
  - **Structured logging & global error handling:** Har error consistent JSON format me milta hai aur secrets logs me print nahi hote.

## Phase B: Auth & Trip Management
- **Kya banaya:** `security.py` (bcrypt + PyJWT), `deps.py`, `auth_service.py`, `trip_service.py`, `routes/health.py`, `routes/auth.py`, aur full authenticated Trip CRUD + versioning + duplicate + ownership checks.
- **Concepts seekhe:**
  - **Password hashing (`bcrypt`):** Passwords kabhi plain text me store nahi hote; random salt ke saath hash hota hai.
  - **JWT (JSON Web Token):** Stateless authentication token jo har protected request ke `Authorization: Bearer` header me jaata hai.
  - **Ownership authorization (`403 Forbidden`):** Login hona hi kaafi nahi — har user sirf apni trips dekh/edit/delete kar sakta hai.
  - **Versioning:** Har edit `trip_versions` table me naya snapshot save karta hai.

## Phase C: Real AI & Travel Companion
- **Kya banaya:** Dedicated prompt templates (`app/ai/prompts/`), `GeminiLLMClient` (HTTP 429 retry/backoff + graceful mock fallback), `OllamaLLMClient` (local free AI), `factory.py`, aur `companion.py` (`POST /api/trips/{id}/modify`).
- **Concepts seekhe:**
  - **Generate -> Check -> Repair Loop:** Agar Reality Checker errors pakadta hai, AI ko errors wapas bhejke ek revision try hota hai.
  - **Patch-based editing:** Travel Companion pura itinerary dubara generate nahi karta — sirf validated `add/remove/move/replace` patch lagata hai aur diff return karta hai.
  - **Fake-based testing:** Tests me real API keys ya internet calls kabhi nahi hote (`httpx.MockTransport`).

## Phase D: Weather, Places, Routing & Discovery
- **Kya banaya:** `TTLCache`, `OpenMeteoClient` (no key), `OSMPlacesClient` (Nominatim throttling + Overpass POIs), `adaptation.py` (rain/heat indoor swap), route optimization endpoint, aur `discovery.py` (verified OSM places alag aur AI hidden gems alag).
- **Concepts seekhe:**
  - **API policy compliance:** User-Agent header, throttling (`>= 1.1s`), aur caching se free APIs block nahi hoti.
  - **Honest data provenance:** Sirf real OSM responses ko `verified` mark karte hain; baaki sab `ai_suggested`.

## Phase E: Frontend (React + TypeScript + Tailwind)
- **Kya banaya:** Complete responsive React app with Landing, Login/Register, Dashboard, New Trip form, Trip Details (day tabs, Leaflet map, Reality panel, Budget chart + live slider, Weather strip, Companion chat + diff, Hidden Gems tab, Packing Checklist tab, PDF export), Compare page, and Public Shared Trip page.
- **Concepts seekhe:**
  - **Component-driven UI:** Har section ek reusable, typed React component hai (`RouteMap`, `BudgetPanel`, `RealityPanel`, `CompanionPanel`).
  - **TanStack Query:** API calls ka caching, loading state, aur automatic refetch handle karta hai.
  - **Client-side PDF & Leaflet maps:** Zero server cost me real interactive maps aur downloadable PDFs.

## Phase F, G & H: Quality, Security, DevOps, Docs & Standout Features
- **Kya banaya:** Dockerfiles + `docker-compose.yml`, GitHub Actions CI, Ruff + pre-commit, security audit report, `README.md`, `ARCHITECTURE.md` (Mermaid), `RESUME.md`, `INTERVIEW_QA.md` (27 Q&As), `DEPLOYMENT.md`, `ROADMAP.md`, shareable links, packing checklist, trip comparison, live budget slider, PWA basics, 20-trip evaluation script, and demo seed data.
- **Concepts seekhe:**
  - **CI (Continuous Integration):** Har push pe GitHub Actions khud lint, tests, coverage, aur build verify karta hai.
  - **Security audits:** `ruff`, `pip-audit`, aur `npm audit` se code quality aur known vulnerabilities check hoti hain.
  - **Measurable engineering:** Resume pe sirf "built an app" nahi — real numbers likhte hain (`23 backend tests`, `90% service coverage`, `100% pass rate on 20 sample trips`).
