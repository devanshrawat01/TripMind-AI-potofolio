"""Unit & mocked integration tests for OSRM routing, Gemini auth errors, geocoding, and log redaction."""

from __future__ import annotations

from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai.base import LLMAuthError
from app.ai.gemini import GeminiLLMClient
from app.logging_config import redact_sensitive
from app.routes.trips import provide_routing_client
from app.services.routing import OSRMRoutingClient, RoutingClient, _route_cache, is_valid_coord
from app.services.weather import OpenMeteoClient, _weather_cache
from tests.conftest import register_and_get_headers, sample_trip_payload


class _FakeRoutingClient(RoutingClient):
    def get_road_route(self, stops, *, profile="driving"):
        return {
            "status": "available",
            "available": True,
            "provider": "osrm",
            "profile": profile,
            "distance_type": "road",
            "distance_km": 6.42,
            "duration_minutes": 18,
            "geometry": {
                "type": "LineString",
                "coordinates": [[75.7873, 26.9124], [75.8054, 26.8951], [75.8267, 26.9239]],
            },
            "legs": [{"leg_index": 0, "distance_km": 6.42, "duration_minutes": 18}],
            "last_updated": "2026-12-21T15:00:00+00:00",
            "message": None,
            "attribution": "Road routing © OSRM / OpenStreetMap contributors",
        }


def test_is_valid_coord():
    assert is_valid_coord(26.9124, 75.7873) is True
    assert is_valid_coord(95.0, 75.0) is False
    assert is_valid_coord(26.9, 181.0) is False
    assert is_valid_coord(float("nan"), 75.0) is False


def test_osrm_client_parses_geojson_and_handles_failures():
    _route_cache.clear()

    def ok_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "code": "Ok",
                "routes": [
                    {
                        "distance": 4520.0,
                        "duration": 780.0,
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [[75.82, 26.92], [75.80, 26.89]],
                        },
                        "legs": [{"distance": 4520.0, "duration": 780.0}],
                    }
                ],
            },
        )

    with httpx.Client(transport=httpx.MockTransport(ok_handler)) as fake_http:
        client = OSRMRoutingClient(http_client=fake_http)
        res = client.get_road_route([(26.92, 75.82), (26.89, 75.80)])
    assert res["available"] is True
    assert res["distance_type"] == "road"
    assert res["distance_km"] == 4.52
    assert res["duration_minutes"] == 13
    assert res["geometry"]["type"] == "LineString"

    # Invalid coordinates rejected cleanly
    bad_coord = OSRMRoutingClient().get_road_route([(999.0, 75.0), (26.89, 75.80)])
    assert bad_coord["available"] is False
    assert bad_coord["status"] == "error"

    # Single stop cannot compute road route
    one_stop = OSRMRoutingClient().get_road_route([(26.92, 75.82)])
    assert one_stop["available"] is False
    assert one_stop["distance_km"] is None

    # Timeout / 429 handled without fake data
    def timeout_handler(_req: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out")

    _route_cache.clear()
    with httpx.Client(transport=httpx.MockTransport(timeout_handler)) as fake_http:
        timed_out = OSRMRoutingClient(http_client=fake_http).get_road_route([(26.92, 75.82), (26.89, 75.80)])
    assert timed_out["available"] is False
    assert timed_out["distance_type"] == "unavailable"
    assert timed_out["geometry"] is None


def test_gemini_invalid_key_not_retried():
    calls = {"count": 0}

    def bad_key_handler(req: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        # Verify responseSchema was sent
        assert b"responseSchema" in req.content
        return httpx.Response(400, json={"error": {"message": "API_KEY_INVALID"}})

    from app.schemas import TripRequest

    req = TripRequest(
        origin="Delhi",
        destination="Jaipur",
        start_date=date(2027, 4, 1),
        end_date=date(2027, 4, 2),
        budget_inr=25000,
    )
    with httpx.Client(transport=httpx.MockTransport(bad_key_handler)) as fake_http:
        gem = GeminiLLMClient(api_key="bad-key", max_retries=2, backoff_base_seconds=0.0, http_client=fake_http)
        with pytest.raises(LLMAuthError):
            gem.generate_itinerary_json(req)
    assert calls["count"] == 1  # Should not retry invalid credentials


def test_weather_parses_current_wind_and_last_updated():
    _weather_cache.clear()
    today = date.today()

    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "current": {
                    "time": f"{today.isoformat()}T14:00",
                    "temperature_2m": 24.6,
                    "relative_humidity_2m": 42,
                    "wind_speed_10m": 11.2,
                    "precipitation": 0.0,
                    "weather_code": 1,
                },
                "daily": {
                    "time": [today.isoformat()],
                    "weather_code": [1],
                    "temperature_2m_max": [27.0],
                    "temperature_2m_min": [13.0],
                    "precipitation_probability_max": [10],
                    "wind_speed_10m_max": [15.4],
                },
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        res = OpenMeteoClient(http_client=fake_http).get_daily_forecast(26.91, 75.78, today, today)
    assert res["available"] is True
    assert res["status"] == "available"
    assert res["current"]["temperature_c"] == 24.6
    assert res["current"]["wind_speed_kmh"] == 11.2
    assert res["days"][0]["wind_speed_max_kmh"] == 15.4
    assert res["last_updated"] is not None


def test_log_redaction_scrubs_keys_and_bearer_tokens():
    sample_google = "Failed calling https://api?key=AIzaSyDummySecretKeyValue1234567890"
    assert "AIza" not in redact_sensitive(sample_google)
    assert "[REDACTED_GOOGLE_KEY]" in redact_sensitive(sample_google)

    sample_bearer = "Header Authorization Bearer eyJhbGciOiJIUzI1NiJ9.abc.def"
    assert "eyJhbGci" not in redact_sensitive(sample_bearer)
    assert "Bearer [REDACTED_TOKEN]" in redact_sensitive(sample_bearer)


def test_route_and_geocode_and_health_endpoints(api_client: TestClient):
    api_client.app.dependency_overrides[provide_routing_client] = lambda: _FakeRoutingClient()  # type: ignore[attr-defined]
    headers = register_and_get_headers(api_client, "route@example.com")
    trip = api_client.post("/api/trips", json=sample_trip_payload(), headers=headers).json()

    route_res = api_client.get(f"/api/trips/{trip['id']}/route?day_number=1&profile=driving", headers=headers)
    assert route_res.status_code == 200
    rdata = route_res.json()
    assert rdata["available"] is True
    assert rdata["distance_type"] == "road"
    assert rdata["distance_km"] == 6.42
    assert rdata["geometry"]["type"] == "LineString"

    geo_res = api_client.get("/api/discovery/geocode?q=Jaipur&limit=3")
    assert geo_res.status_code == 200
    assert geo_res.json()["status"] == "available"
    assert geo_res.json()["count"] >= 1

    health = api_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["routing_provider"] == "osrm"
    assert health.json()["llm_configured"] is True


def test_overpass_mirror_failover_and_name_en():
    from app.services.places import OSMPlacesClient, _poi_cache

    _poi_cache.clear()
    seen_urls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen_urls.append(str(req.url))
        if len(seen_urls) == 1:
            return httpx.Response(502, text="at capacity")
        if len(seen_urls) == 2:
            # Simulate HTML error page returned with HTTP 200
            return httpx.Response(200, text="<html><body>busy</body></html>")
        return httpx.Response(
            200,
            json={
                "elements": [
                    {
                        "id": 999,
                        "lat": 26.9117,
                        "lon": 75.8195,
                        "tags": {"name": "एल्बर्ट हॉल", "name:en": "Albert Hall", "tourism": "museum"},
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        osm = OSMPlacesClient(http_client=fake_http, throttle=False)
        osm.overpass_urls = [
            "https://primary.invalid/api/interpreter",
            "https://html-mirror.invalid/api/interpreter",
            "https://working-mirror.invalid/api/interpreter",
        ]
        pois = osm.search_pois(26.9124, 75.7873, limit=5)

    assert len(seen_urls) == 3
    assert len(pois) == 1
    assert pois[0]["name"] == "Albert Hall"
    assert pois[0]["source"] == "verified"
    assert pois[0]["provider_endpoint"] == "https://working-mirror.invalid/api/interpreter"


def test_reverse_geocode_nearby_weather_and_public_route_endpoints(api_client: TestClient):
    api_client.app.dependency_overrides[provide_routing_client] = lambda: _FakeRoutingClient()  # type: ignore[attr-defined]

    rev = api_client.get("/api/discovery/reverse-geocode?lat=26.9124&lon=75.7873")
    assert rev.status_code == 200
    assert rev.json()["available"] is True
    assert rev.json()["location"]["city"] == "Jaipur"

    nearby = api_client.get(
        "/api/discovery/nearby?lat=26.9124&lon=75.7873&categories=attraction,restaurant,hotel,hospital,fuel,park"
    )
    assert nearby.status_code == 200
    assert nearby.json()["available"] is True
    assert nearby.json()["count"] == 2

    wx = api_client.get("/api/discovery/weather?lat=26.9124&lon=75.7873&days=7")
    assert wx.status_code == 200
    assert wx.json()["available"] is True
    assert len(wx.json()["days"]) == 7

    rt = api_client.post(
        "/api/discovery/route",
        json={
            "stops": [
                {"latitude": 28.6139, "longitude": 77.2090, "label": "Delhi"},
                {"latitude": 26.9124, "longitude": 75.7873, "label": "Jaipur"},
            ],
            "profile": "driving",
            "optimize_order": False,
        },
    )
    assert rt.status_code == 200
    assert rt.json()["distance_type"] == "road"
    assert rt.json()["geometry"]["type"] == "LineString"


def test_overpass_dedup_and_1char_filter_and_categories():
    from app.services.places import OSMPlacesClient, _poi_cache

    _poi_cache.clear()

    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "elements": [
                    {"id": 1, "lat": 26.91, "lon": 75.81, "tags": {"name": "M", "tourism": "attraction"}},
                    {"id": 2, "lat": 26.91, "lon": 75.82, "tags": {"name": "Spice Court", "amenity": "restaurant"}},
                    {"id": 2, "lat": 26.91, "lon": 75.82, "tags": {"name": "Spice Court", "amenity": "restaurant"}},
                    {"id": 3, "lat": 26.92, "lon": 75.80, "tags": {"name": "City Hotel", "tourism": "hotel"}},
                    {"id": 4, "lat": 26.90, "lon": 75.79, "tags": {"name": "SMS Hospital", "amenity": "hospital"}},
                    {"id": 5, "lat": 26.93, "lon": 75.78, "tags": {"name": "HP Pump", "amenity": "fuel"}},
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        osm = OSMPlacesClient(http_client=fake_http, throttle=False)
        osm.overpass_urls = ["https://mock-overpass.invalid/api/interpreter"]
        pois = osm.search_pois(
            26.91, 75.80, categories=["restaurant", "hotel", "hospital", "fuel", "attraction"], limit=10
        )

    names = [p["name"] for p in pois]
    assert "M" not in names  # 1-char garbage node filtered
    assert names.count("Spice Court") == 1  # duplicate osm_id/name deduplicated
    cats = {p["name"]: p["category"] for p in pois}
    assert cats["Spice Court"] == "restaurant"
    assert cats["City Hotel"] == "hotel"
    assert cats["SMS Hospital"] == "hospital"
    assert cats["HP Pump"] == "fuel"


def test_blank_database_url_defaults_to_anchored_sqlite():
    from app.config import DEFAULT_SQLITE_URL, Settings

    s = Settings(database_url="", _env_file=None)  # type: ignore[call-arg]
    assert s.database_url == DEFAULT_SQLITE_URL
    s_ws = Settings(database_url="   ", _env_file=None)  # type: ignore[call-arg]
    assert s_ws.database_url == DEFAULT_SQLITE_URL


def test_gemini_404_and_thought_part_handling():
    from datetime import date

    from app.ai.base import LLMError
    from app.ai.gemini import GeminiLLMClient
    from app.schemas import TripRequest

    req = TripRequest(
        origin="Delhi",
        destination="Jaipur",
        start_date=date(2027, 4, 1),
        end_date=date(2027, 4, 2),
        budget_inr=25000,
    )

    def handler_404(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": {"message": "model not found"}})

    with httpx.Client(transport=httpx.MockTransport(handler_404)) as fake_http:
        gem = GeminiLLMClient(api_key="test-key", model="bad-model", max_retries=0, http_client=fake_http)
        with pytest.raises(LLMError) as exc_info:
            gem.generate_itinerary_json(req)
    assert "404" in str(exc_info.value)
    assert "gemini-3.5-flash-lite" in str(exc_info.value)

    def handler_thought(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "thinking...", "thought": True},
                                {"text": '{"ok": true}', "thoughtSignature": "abc"},
                            ]
                        }
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler_thought)) as fake_http:
        gem = GeminiLLMClient(api_key="test-key", model="gemini-3.5-flash-lite", http_client=fake_http)
        out = gem.generate_itinerary_json(req)
    assert out == '{"ok": true}'
