# Resume Bullets & Portfolio Summary — TripMind AI

> Every metric below comes directly from real test, coverage, and evaluation outputs executed in this repository.

## Resume Bullets (Pick 3–5)

- **Architected TripMind AI**, a zero-cost full-stack travel planning platform (**FastAPI, SQLAlchemy 2.x, Alembic, React 18, TypeScript, Tailwind CSS**) separating creative AI itinerary generation from deterministic validation, routing, and INR budgeting logic via a layered `routes → services → AI/data` design.
- **Engineered a deterministic Travel Reality Checker & repair loop** that scores schedules (0–100) for operating hours, haversine-based travel gaps, daily transit limits, and route backtracking (nearest-neighbor + 2-opt); achieved **100% zero-error realistic pass rate across a 20-trip evaluation benchmark** (`scripts/eval_trips.py`) with **90% pytest coverage on `app/services` (23 backend tests)**.
- **Built a patch-based AI Travel Companion** (`POST /api/trips/{id}/modify`) that converts natural-language edits into Pydantic-validated `add/remove/move/replace` operations applied deterministically with structured diffs and version history (`trip_versions`), avoiding full itinerary regeneration.
- **Integrated zero-key external APIs & multi-provider LLM abstraction** supporting Mock, Google Gemini free tier (HTTP 429 retry/backoff + graceful fallback), and local Ollama, alongside TTL-cached **Open-Meteo** weather adaptation and throttled **OpenStreetMap (Nominatim/Overpass)** discovery with strict `verified` vs `ai_suggested` provenance badges.
- **Delivered a responsive, portfolio-ready React frontend** featuring interactive **Leaflet/OSM** route maps, **Recharts** INR budget breakdowns with a live target-budget slider, client-side **jsPDF** export, read-only public share links, weather-aware packing checklists, **Vitest/RTL tests (5 passing)**, and **GitHub Actions CI**.

## Short GitHub / LinkedIn Project Summary

> Built **TripMind AI**, a zero-cost AI travel planner designed around honesty over hype. Unlike generic LLM wrappers, TripMind validates every itinerary with a deterministic Travel Reality Checker (travel-time gaps, hours, route backtracking), labels every cost as an INR estimate, tags real OpenStreetMap POIs separately from AI suggestions, supports natural-language patch editing with diffs, adapts to live Open-Meteo rain/heat forecasts, and exports clean PDF schedules — all runnable offline in mock mode with no API keys.
>
> **Stack:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, React, TypeScript, Tailwind CSS, Leaflet + OpenStreetMap, Open-Meteo, Recharts, jsPDF, Docker Compose, GitHub Actions.
