"""LIVE external API verification tests.

Run explicitly (never in default mocked test suite):
    backend\\.venv\\Scripts\\python.exe -m pytest -m live -v -s

Every passing test calls a REAL external API with NO mocks or fakes.
Gemini is marked skipped cleanly if GEMINI_API_KEY is not configured.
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
def test_live_open_meteo_current_and_forecast():
    _weather_cache.clear()
    today = date.today()
    end = today + timedelta(days=3)
    res = OpenMeteoClient().get_daily_forecast(26.9124, 75.7873, today, end)
    assert res["available"] is True, res.get("message")
    assert res["source"] == "open-meteo"
    assert res["status"] == "available"
    assert res["current"] is not None
    assert "temperature_c" in res["current"]
    assert "wind_speed_kmh" in res["current"]
    assert len(res["days"]) >= 3
    assert res["last_updated"] is not None

    # Out-of-range future date must return unavailable (never fake data)
    far = today + timedelta(days=60)
    oos = OpenMeteoClient().get_daily_forecast(26.9124, 75.7873, far, far + timedelta(days=2))
    assert oos["available"] is False
    assert oos["status"] == "unavailable"
    assert oos["days"] == []

    # Invalid coordinates rejected
    bad = OpenMeteoClient().get_daily_forecast(120.0, 200.0, today, end)
    assert bad["available"] is False
    assert bad["status"] == "error"


@pytest.mark.live
def test_live_nominatim_multiple_cities_and_ambiguous():
    _geo_cache.clear()
    client = OSMPlacesClient()

    jaipur = client.geocode_candidates("Jaipur, India", limit=2)
    assert len(jaipur) >= 1
    assert jaipur[0]["source"] == "verified"
    assert 26.0 < jaipur[0]["latitude"] < 28.0

    tokyo = client.geocode_candidates("Tokyo, Japan", limit=2)
    assert len(tokyo) >= 1
    assert 35.0 < tokyo[0]["latitude"] < 36.5

    # Ambiguous city query should return multiple distinct candidates
    springfield = client.geocode_candidates("Springfield", limit=5)
    assert len(springfield) >= 2

    # Invalid nonsense location should return empty list cleanly
    invalid = client.geocode_candidates("zzzznotarealplace987654321", limit=3)
    assert invalid == []


@pytest.mark.live
def test_live_overpass_pois_with_mirror_failover():
    _poi_cache.clear()
    pois = OSMPlacesClient().search_pois(26.9124, 75.7873, radius_m=3500, limit=6)
    assert len(pois) >= 1, "No Overpass mirror returned POIs"
    assert all(p["source"] == "verified" for p in pois)
    assert all(-90 <= p["latitude"] <= 90 and -180 <= p["longitude"] <= 180 for p in pois)


@pytest.mark.live
def test_live_osrm_road_routing():
    _route_cache.clear()
    # Hawa Mahal -> Albert Hall Museum -> Amber Fort (Jaipur)
    stops = [(26.9239, 75.8267), (26.8951, 75.8054), (26.9855, 75.8513)]
    res = OSRMRoutingClient().get_road_route(stops, profile="driving")
    assert res["available"] is True, res.get("message")
    assert res["distance_type"] == "road"
    assert res["distance_km"] is not None and res["distance_km"] > 5.0
    assert res["duration_minutes"] is not None and res["duration_minutes"] >= 5
    assert res["geometry"]["type"] == "LineString"
    assert len(res["geometry"]["coordinates"]) >= 10
    assert len(res["legs"]) == 2

    # Invalid coordinates rejected cleanly without calling OSRM
    bad = OSRMRoutingClient().get_road_route([(95.0, 75.0), (26.89, 75.80)])
    assert bad["available"] is False
    assert bad["status"] == "error"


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
