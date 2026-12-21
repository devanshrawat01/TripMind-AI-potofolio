# TripMind AI — External API Integrations Guide

This document describes every external provider used by TripMind AI, whether it requires an API key, its licensing/usage limits, caching policy, and fallback behavior.

| Integration | Provider | Key Required? | Free Tier / Policy | Backend Service | Cache TTL | Failure / Fallback Behavior |
| --- | --- | --- | --- | --- | --- | --- |
| **AI Itinerary & Companion** | Google Gemini (`gemini-2.5-flash`) | Yes (`GEMINI_API_KEY`) | Free tier available via Google AI Studio (rate limits apply; check current quota). | `app/ai/gemini.py` | None | Retries 429/5xx with exponential backoff; rejects invalid key (`401/403`/`API_KEY_INVALID`) immediately. Falls back to `MockLLMClient` with `generation_status: "fallback"` and a visible UI warning banner. |
| **Optional Local AI** | Ollama (`llama3.2`) | No | Free, local execution (requires Ollama installed & running). | `app/ai/ollama.py` | None | Falls back to mock mode with visible warning banner if unreachable. |
| **Weather (Current + Forecast)** | Open-Meteo | No | Free for non-commercial use; ~16-day forecast horizon. Commercial production requires a paid Open-Meteo plan. | `app/services/weather.py` | 30 min | Returns `available: false`, `status: "unavailable"|"error"`, explicit message. Never fabricates weather. |
| **Geocoding** | OpenStreetMap Nominatim | No | Strict fair-use policy: max 1 req/sec, mandatory descriptive `User-Agent`, attribution required. Not for heavy autocomplete traffic. | `app/services/places.py` | 24 hr | Throttled `>= 1.1s` between live calls. Returns empty candidate list with `status: "unavailable"` on failure. |
| **Points of Interest** | OpenStreetMap Overpass | No | Fair-use public endpoint; can rate-limit or time out under load. | `app/services/places.py` | 1 hr | Returns `[]` cleanly; itinerary marks only returned OSM POIs as `source: "verified"`. |
| **Road Routing & Geometry** | OSRM (`router.project-osrm.org`) | No | Public demo server is **for light testing/portfolio demos only**, NOT unlimited production traffic. Self-host OSRM or use a commercial provider for scale. | `app/services/routing.py` | 1 hr | Returns `available: false`, `distance_type: "unavailable"`, `distance_km: null`, `geometry: null`. UI displays an amber notice and dashed straight connector. |
| **Map Tiles** | OpenStreetMap via Leaflet | No | Standard OSM tile attribution required (`© OpenStreetMap contributors`). | `frontend/src/components/RouteMap.tsx` | Browser | Tiles cached by browser; markers/popups still render. |

## API Registration Steps

### Google Gemini (`GEMINI_API_KEY`)
1. Open [Google AI Studio](https://aistudio.google.com/).
2. Sign in with a Google account and click **Get API key** → **Create API key**.
3. Copy `.env.example` to `.env` in the repo root (or `backend/.env`).
4. Set:
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_real_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```
5. Restart the backend and check `GET http://localhost:8000/api/health` — verify `"llm_provider": "gemini"` and `"llm_configured": true`.

> **Security:** Never place `GEMINI_API_KEY` in `frontend/.env`, never prefix it with `VITE_`, and never commit `.env`.

## New Endpoints Added in Production Upgrade
- `GET /api/discovery/geocode?q=<place>&limit=5` — Returns multiple validated coordinate candidates from Nominatim (handles ambiguous city names) with OSM attribution.
- `GET /api/trips/{trip_id}/route?day_number=1&profile=driving` — Returns real OSRM GeoJSON `LineString`, road distance (km), driving duration (min), per-leg breakdown, and explicit `status`/`distance_type`.
- `GET /api/trips/{trip_id}/weather` — Now includes `current` weather, `wind_speed_max_kmh`, `last_updated` UTC timestamp, `status` (`available`/`partial`/`unavailable`/`error`), and `forecast_type`.
- `GET /api/health` — Now reports `llm_provider`, `llm_configured`, `gemini_model`, `weather_provider`, `geocoding_provider`, `routing_provider`, and `database` connectivity without leaking secrets.

## Troubleshooting
- **`GEMINI_API_KEY rejected (HTTP 401/403)`:** Key is invalid, revoked, or restricted in Google AI Studio.
- **`OSRM routing unavailable / timed out`:** Public OSRM demo server may be throttled; retry shortly or point `OSRM_BASE_URL` to a self-hosted OSRM instance.
- **`Forecast data is not yet available`:** Trip dates are more than 16 days ahead (or in the past). Open-Meteo's free forecast endpoint only covers today through +15 days.
- **Database split file warning:** Default SQLite path is now anchored to `backend/tripmind.db` regardless of which folder you run `uvicorn` from.
