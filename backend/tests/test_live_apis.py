"""LIVE external API verification tests.

Run explicitly (never in default mocked test suite):
    backend\\.venv\\Scripts\\python.exe -m pytest -m live -v

Each test calls a REAL external provider over the internet. Gemini is skipped
cleanly if GEMINI_API_KEY is not configured.
"""

from __future__ import annotations

import os
from datetime import date, timedelta

import pytest

from app.ai.gemini import GeminiLLMClient
from app.schemas import Itinerary, TripRequest
from app.services.places import OSMPlacesClient, _geo_cache, _poi_cache
from app.services.routing import OSRMRoutingClient, _route_cache
from app.services.weather import OpenMeteoClient, _weather_cache


@pytest.mark.live
def test_live_open_meteo_weather():
    _weather_cache.clear()
    today = date.today()
    end = today + timedelta(days=2)
    res = OpenMeteoClient().get_daily_forecast(26.9124, 75.7873, today, end)
    assert res["available"] is True, res.get("message")
    assert res["source"] == "open-meteo"
    assert res["current"] is not None
    assert "temperature_c" in res["current"]
    assert len(res["days"]) >= 2
    assert res["last_updated"] is not None


@pytest.mark.live
def test_live_nominatim_geocoding():
    _geo_cache.clear()
    candidates = OSMPlacesClient().geocode_candidates("Jaipur, India", limit=3)
    assert len(candidates) >= 1
    first = candidates[0]
    assert first["source"] == "verified"
    assert 26.0 < first["latitude"] < 28.0
    assert 74.5 < first["longitude"] < 77.0


@pytest.mark.live
def test_live_osrm_road_routing():
    _route_cache.clear()
    # Hawa Mahal -> Albert Hall Museum, Jaipur
    stops = [(26.9239, 75.8267), (26.8951, 75.8054)]
    res = OSRMRoutingClient().get_road_route(stops, profile="driving")
    assert res["available"] is True, res.get("message")
    assert res["distance_type"] == "road"
    assert res["distance_km"] is not None and res["distance_km"] > 1.0
    assert res["duration_minutes"] is not None and res["duration_minutes"] >= 1
    assert res["geometry"]["type"] == "LineString"
    assert len(res["geometry"]["coordinates"]) >= 5


@pytest.mark.live
def test_live_overpass_pois():
    _poi_cache.clear()
    pois = OSMPlacesClient().search_pois(26.9124, 75.7873, radius_m=3000, limit=5)
    # Overpass public endpoint can occasionally throttle; report clearly if empty
    assert isinstance(pois, list)
    if not pois:
        pytest.skip("Public Overpass returned empty/rate-limited response during this run.")
    assert all(p["source"] == "verified" for p in pois)


@pytest.mark.live
def test_live_gemini_itinerary_generation():
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    if not api_key:
        pytest.skip("BLOCKED: GEMINI_API_KEY is not configured in this environment.")

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    req = TripRequest(
        origin="Delhi",
        destination="Jaipur",
        start_date=date.today() + timedelta(days=3),
        end_date=date.today() + timedelta(days=4),
        travelers=2,
        budget_inr=30000,
        budget_tier="mid",
        pace="relaxed",
        interests=["heritage", "food"],
    )
    raw = GeminiLLMClient(api_key=api_key, model=model).generate_itinerary_json(req)
    itin = Itinerary.model_validate_json(raw)
    assert len(itin.days) == 2
    assert len(itin.days[0].activities) >= 1
