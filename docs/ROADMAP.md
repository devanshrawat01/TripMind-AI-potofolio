# TripMind AI — Roadmap

## Completed in Phase H (Standout Features)
- [x] **Shareable read-only trip link** (`/shared/:token` backed by random URL-safe token)
- [x] **Smart packing checklist** generated from itinerary categories and live weather forecast (offline `localStorage` persistence)
- [x] **Side-by-side trip comparison** (`/compare`) across score, cost, distance, and transit time
- [x] **Live budget slider** re-optimizing tier & savings suggestions on the fly
- [x] **Offline-friendly PWA basics** (`manifest.webmanifest` + service worker caching app shell)
- [x] **20-trip evaluation script** (`backend/scripts/eval_trips.py`)
- [x] **Demo seed data** (`backend/scripts/seed_demo.py`) for instant recruiter demos

## Next High-Value Improvements (Prioritized)
1. **Resolve npm major security advisories:** Upgrade `react-router-dom` v6 → v7 and `jspdf` v2 → v4 (breaking changes, deferred safely to avoid rushed regressions).
2. **Real routing geometry (OSRM / OpenRouteService free tier):** Replace straight dashed polylines with actual road paths on Leaflet.
3. **Redis caching layer:** Replace in-memory `TTLCache` when scaling backend to multiple workers.
4. **Version rollback UI:** Allow clicking any snapshot in `trip_versions` to preview diff or restore directly from the browser.
5. **Drag-and-drop activity reordering:** Reorder stops visually on each day and trigger live Reality Checker recalculation.
6. **Playwright E2E tests:** Automate full browser flow (register → create trip → companion edit → export PDF) in CI.
7. **Collaborative trips:** Invite friends to view/comment/vote on activities.
