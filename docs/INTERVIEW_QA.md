# Interview Q&A — TripMind AI (27 Beginner-Friendly Questions)

Short, spoken-English answers with quick Hinglish hints so you can explain every design decision confidently.

---

### Architecture & Design

**1. What is TripMind AI in 30 seconds?**  
TripMind AI is a full-stack travel planner that runs at zero cost. Instead of blindly trusting an LLM, it pairs AI itinerary generation with deterministic checks for travel times, route backtracking, and INR budget estimates, plus live weather and maps.  
*Hinglish hint:* "Sirf AI wrapper nahi hai — AI creativity deta hai, Python rules accuracy check karte hain."

**2. Why did you use a layered architecture (`routes → services → AI/data`)?**  
Keeping route handlers thin makes business logic reusable, readable, and easy to test without spinning up HTTP servers.  
*Hinglish hint:* "Routes sirf request leke response dete hain; asli dimaag services me hai."

**3. Why SQLite by default and PostgreSQL-compatible via `DATABASE_URL`?**  
SQLite needs zero setup for beginners and local demos. Because I used SQLAlchemy 2.x ORM and standard JSON columns with Alembic migrations, switching to PostgreSQL in production is just a one-line env var change.  
*Hinglish hint:* "Local ke liye zero-setup, prod ke liye ek env variable change."

**4. What are the three database tables and how do they relate?**  
`users` (1-to-many) `trips` (1-to-many) `trip_versions`. Every manual edit, companion patch, weather adaptation, or route optimization saves a snapshot in `trip_versions`.

**5. Why did you avoid putting API keys in the frontend?**  
Anything shipped to the browser is visible to anyone via DevTools. Keeping LLM keys exclusively in backend environment variables prevents theft and quota abuse.

---

### Deterministic Logic vs AI

**6. Why not let the LLM calculate the budget and travel times?**  
LLMs predict text tokens, so they hallucinate arithmetic and driving distances. Deterministic Python (`haversine_km`, `budget.py`, `reality_checker.py`) is 100% reproducible, fast, free, and testable.  
*Hinglish hint:* "Maths aur distance code se, creativity AI se."

**7. How does the Travel Reality Checker work?**  
It checks five things per day: activity count vs pace, `08:00–21:00` window, travel gap between consecutive stops (error if insufficient), excessive daily travel distance/time, and route backtracking. It outputs a 0–100 score, verdict (`realistic`/`tight`/`unrealistic`), issues, and reorder suggestions.

**8. How does your distance and travel-time estimate work?**  
I compute great-circle distance using the Haversine formula, multiply by a `1.3x` road detour factor, divide by an average city speed (`22 km/h`), and add a 5-minute gate/parking buffer.

**9. How does route optimization reduce backtracking?**  
It anchors the first morning stop and applies a greedy nearest-neighbor pass followed by a 2-opt swap improvement loop to shorten the total daily polyline.

**10. What is the "Generate → Check → Repair" loop?**  
After validating the LLM's JSON with Pydantic, the Reality Checker runs. If it finds `error`-severity issues, we send the exact issue list back to the LLM for one repair revision, re-check it, and keep the repaired version only if its score is equal or better.

---

### AI Providers & Travel Companion

**11. Why does the app default to mock mode?**  
So anyone (recruiters, reviewers, CI) can clone and run the full app end-to-end with zero cost and zero API keys. Placeholder stops are honestly prefixed `[MOCK]`.

**12. How do you swap between Mock, Gemini, and Ollama?**  
All three implement the abstract `LLMClient` interface (`backend/app/ai/base.py`). A factory function reads `LLM_PROVIDER` from env settings and injects the active client via FastAPI `Depends()`.

**13. How do you handle Gemini HTTP 429 rate limits?**  
`GeminiLLMClient` retries with exponential backoff (`backoff_base * 2^attempt`). If quota is still exhausted, the planner catches `LLMQuotaError`, falls back to `MockLLMClient`, and returns a visible `fallback_message` banner in the UI.

**14. How do you handle invalid JSON from an LLM?**  
First I strip markdown code fences and slice `{...}`, then validate strictly with Pydantic. If parsing or validation fails, I retry once with the exact Pydantic error message fed back to the model.

**15. How is the AI Travel Companion different from regenerating a trip?**  
Instead of regenerating all days (which loses user edits and wastes tokens), it returns a structured `CompanionPatchPlan` of `add`/`remove`/`move`/`replace` operations. Python applies them deterministically, re-runs checks & budget, saves a version, and returns a readable diff.

---

### Data Integrity, Weather & Maps

**16. How do you ensure honesty around prices and places?**  
Every cost is labelled `estimate` with visible assumptions. Every activity carries `source: "verified" | "ai_suggested"`, and only records returned directly by OpenStreetMap APIs earn `verified`.

**17. Why did you choose Leaflet + OpenStreetMap over Google Maps?**  
Google Maps requires a billing card and incurs usage fees. Leaflet + OpenStreetMap is free, open-source, lightweight, and supports custom numbered markers and polylines cleanly.

**18. How do you respect Nominatim and Overpass fair-use policies?**  
I send a descriptive `User-Agent` header, throttle Nominatim calls to at least 1.1 seconds apart, and cache results in a thread-safe in-memory TTL cache.

**19. What happens if a trip date is 3 months in the future for weather?**  
Open-Meteo's free forecast covers ~16 days. When dates fall outside that range, the service returns `available: false` with an honest message instead of showing fake weather.

**20. How does Dynamic Trip Adaptation work?**  
`POST /api/trips/{id}/adapt` checks each day's forecast. On rainy (`>=50%` chance or rain WMO code) or extreme-heat (`>=40°C`) days, it swaps outdoor stops for indoor alternatives and saves a new version.

---

### Security, Testing & DevOps

**21. How is authentication secured?**  
Passwords are salted and hashed with `bcrypt` (`rounds=12`). Login issues an HS256 JWT signed with `JWT_SECRET_KEY`. Every trip endpoint verifies both the JWT and `trip.user_id == current_user.id`, returning `403 Forbidden` otherwise.

**22. How do you prevent API abuse and brute-force logins?**  
Using `slowapi` rate limiting (stricter limits on `/api/auth/*`), CORS locked to configured origins, Pydantic input length/range limits, and basic security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).

**23. How do you test external APIs and LLMs without burning quota?**  
FastAPI dependency overrides inject `FakePlacesClient`, `FakeWeatherClient`, and fake `LLMClient` subclasses in pytest. Low-level HTTP clients (`Gemini`, `Ollama`, `Open-Meteo`, `OSM`) are tested with `httpx.MockTransport`.

**24. What does your evaluation script measure?**  
`scripts/eval_trips.py` runs 20 diverse Indian trips through the pipeline and prints the Reality Checker pass rate, zero-error rate, average score, and within-budget rate — giving measurable quality metrics.

**25. Why did you choose client-side PDF export (`jsPDF`)?**  
It is free, runs instantaneously in the browser with no headless Chromium server cost, and produces structured tables with an explicit "prices are estimates" warning.

**26. What is the difference between a public share token and a normal trip ID?**  
Normal `/api/trips/{id}` routes require JWT + ownership. `/api/public/trips/{token}` uses an unguessable random `secrets.token_urlsafe(18)` token and exposes only a read-only view.

**27. If you had 2 more weeks, what would you improve first?**  
Move the in-memory TTL cache to Redis for multi-worker deployments, upgrade `jspdf`/`react-router-dom` majors after security audit review, add Playwright end-to-end tests, and add collaborative multi-user editing.
