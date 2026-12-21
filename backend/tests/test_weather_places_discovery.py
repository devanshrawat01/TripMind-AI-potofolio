"""Tests for Open-Meteo, Nominatim/Overpass, adaptation, routing, and hidden gems."""

from datetime import date, timedelta

import httpx
from fastapi.testclient import TestClient

from app.services.cache import TTLCache
from app.services.places import OSMPlacesClient, _geo_cache, _poi_cache
from app.services.weather import OpenMeteoClient, _weather_cache
from tests.conftest import register_and_get_headers, sample_trip_payload


def test_open_meteo_client_with_fake_http_and_out_of_range():
    _weather_cache.clear()
    today = date.today()

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "daily": {
                    "time": [today.isoformat()],
                    "weathercode": [63],
                    "temperature_2m_max": [31.5],
                    "temperature_2m_min": [22.0],
                    "precipitation_probability_max": [80],
                }
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        wx = OpenMeteoClient(http_client=fake_http)
        res = wx.get_daily_forecast(26.91, 75.78, today, today)
        assert res["available"] is True
        assert res["days"][0]["is_rainy"] is True
        assert res["days"][0]["source"] == "verified"

        # Far future date beyond 16-day forecast returns graceful unavailable message
        far = today + timedelta(days=45)
        oos = wx.get_daily_forecast(26.91, 75.78, far, far)
        assert oos["available"] is False
        assert oos["days"] == []


def test_osm_places_client_with_fake_http():
    _geo_cache.clear()
    _poi_cache.clear()

    def handler(request: httpx.Request) -> httpx.Response:
        if "search" in str(request.url):
            assert "User-Agent" in request.headers
            return httpx.Response(
                200,
                json=[{"display_name": "Jaipur, Rajasthan", "lat": "26.9124", "lon": "75.7873"}],
            )
        return httpx.Response(
            200,
            json={
                "elements": [
                    {"id": 1, "lat": 26.92, "lon": 75.82, "tags": {"name": "City Palace", "tourism": "attraction"}},
                    {"id": 2, "lat": 26.90, "lon": 75.80, "tags": {"name": "State Museum", "tourism": "museum"}},
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        osm = OSMPlacesClient(http_client=fake_http, throttle=False)
        geo = osm.geocode("Jaipur")
        assert geo is not None and geo["source"] == "verified"
        pois = osm.search_pois(geo["latitude"], geo["longitude"])
        assert len(pois) == 2
        assert pois[1]["is_outdoor"] is False
        assert all(p["source"] == "verified" for p in pois)


def test_ttl_cache_expiry():
    c = TTLCache(default_ttl_seconds=10)
    c.set("k", "v", ttl_seconds=10)
    assert c.get("k") == "v"
    c.set("expired", "old", ttl_seconds=-1)
    assert c.get("expired") is None


def test_weather_adapt_route_and_discovery_endpoints(api_client: TestClient):
    headers = register_and_get_headers(api_client, "wx@example.com")
    trip = api_client.post("/api/trips", json=sample_trip_payload(), headers=headers).json()
    trip_id = trip["id"]

    wx = api_client.get(f"/api/trips/{trip_id}/weather", headers=headers)
    assert wx.status_code == 200
    assert wx.json()["available"] is True

    adapted = api_client.post(f"/api/trips/{trip_id}/adapt", headers=headers)
    assert adapted.status_code == 200
    assert adapted.json()["weather_available"] is True
    assert len(adapted.json()["adaptations"]) >= 1

    opt = api_client.post(
        f"/api/trips/{trip_id}/optimize-route",
        json={"apply": True},
        headers=headers,
    )
    assert opt.status_code == 200
    assert "total_distance_saved_km" in opt.json()

    gems = api_client.get("/api/discovery/hidden-gems?destination=Jaipur&interests=food,culture")
    assert gems.status_code == 200
    gdata = gems.json()
    assert gdata["verified_places_status"] == "available"
    assert all(p["source"] == "verified" for p in gdata["verified_places"])
    assert all(p["source"] == "ai_suggested" for p in gdata["ai_hidden_gems"])
    assert len(gdata["alternative_destinations"]) >= 2
