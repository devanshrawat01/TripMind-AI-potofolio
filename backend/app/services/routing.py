"""Real road-routing service powered by OSRM (GeoJSON geometry, road distance & duration).

Never presents straight-line haversine distance as driving distance.
If OSRM is unavailable, returns explicit `status: "unavailable"` with `distance_km: null`.
"""

from __future__ import annotations

import logging
import math
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.services.cache import TTLCache

logger = logging.getLogger(__name__)
_route_cache = TTLCache(default_ttl_seconds=3600)


def is_valid_coord(latitude: float, longitude: float) -> bool:
    """Validate finite WGS84 coordinates."""
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return False
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0


class RoutingClient(ABC):
    @abstractmethod
    def get_road_route(
        self, stops: list[tuple[float, float]], *, profile: str = "driving"
    ) -> dict[str, Any]:
        """Return real road route dictionary with GeoJSON geometry, distance_km, duration_minutes."""


class OSRMRoutingClient(RoutingClient):
    """Calls an OSRM HTTP endpoint (public demo or self-hosted via OSRM_BASE_URL)."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        settings = get_settings()
        self.base_url = settings.osrm_base_url.rstrip("/")
        self.timeout = settings.external_api_timeout_seconds
        self.max_retries = settings.external_api_max_retries
        self.cache_ttl = settings.cache_ttl_seconds
        self.user_agent = settings.geo_user_agent
        self._http_client = http_client

    def _unavailable(self, status: str, message: str) -> dict[str, Any]:
        return {
            "status": status,
            "available": False,
            "provider": "osrm",
            "distance_type": "unavailable",
            "distance_km": None,
            "duration_minutes": None,
            "geometry": None,
            "legs": [],
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "message": message,
            "attribution": "Road routing © OSRM / OpenStreetMap contributors",
        }

    def get_road_route(
        self, stops: list[tuple[float, float]], *, profile: str = "driving"
    ) -> dict[str, Any]:
        if len(stops) < 2:
            return self._unavailable(
                "unavailable",
                "At least 2 valid stops are required to compute a road route.",
            )

        if profile not in ("driving", "walking", "cycling"):
            profile = "driving"

        for lat, lon in stops:
            if not is_valid_coord(lat, lon):
                return self._unavailable(
                    "error",
                    "One or more stop coordinates are invalid (latitude/longitude out of bounds).",
                )

        # Limit coordinates to avoid huge requests on public OSRM servers
        capped_stops = stops[:25]
        # OSRM expects longitude,latitude pairs separated by semicolons
        coord_str = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in capped_stops)
        cache_key = f"osrm:{profile}:{coord_str}"
        cached = _route_cache.get(cache_key)
        if cached is not None:
            return cached

        url = f"{self.base_url}/route/v1/{profile}/{coord_str}"
        params = {
            "overview": "full",
            "geometries": "geojson",
            "steps": "false",
        }
        headers = {"User-Agent": self.user_agent}

        for attempt in range(self.max_retries + 1):
            try:
                if self._http_client is not None:
                    resp = self._http_client.get(
                        url, params=params, headers=headers, timeout=self.timeout
                    )
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        resp = client.get(url, params=params, headers=headers)

                if resp.status_code in (429, 500, 502, 503, 504):
                    if attempt < self.max_retries:
                        time.sleep(0.5 * (attempt + 1))
                        continue
                    return self._unavailable(
                        "unavailable",
                        f"OSRM routing returned HTTP {resp.status_code}. Try again shortly.",
                    )
                resp.raise_for_status()
                data = resp.json()
                if data.get("code") != "Ok" or not data.get("routes"):
                    return self._unavailable(
                        "unavailable",
                        "No drivable road route was found between the selected stops.",
                    )

                route = data["routes"][0]
                geom = route.get("geometry")
                if not geom or geom.get("type") != "LineString" or not geom.get("coordinates"):
                    return self._unavailable(
                        "error",
                        "Routing provider returned an unexpected geometry format.",
                    )

                distance_km = round(float(route["distance"]) / 1000.0, 2)
                duration_minutes = max(1, round(float(route["duration"]) / 60.0))
                legs = [
                    {
                        "leg_index": idx,
                        "distance_km": round(float(leg.get("distance", 0.0)) / 1000.0, 2),
                        "duration_minutes": max(1, round(float(leg.get("duration", 0.0)) / 60.0)),
                    }
                    for idx, leg in enumerate(route.get("legs") or [])
                ]

                result = {
                    "status": "available",
                    "available": True,
                    "provider": "osrm",
                    "profile": profile,
                    "distance_type": "road",
                    "distance_km": distance_km,
                    "duration_minutes": duration_minutes,
                    "geometry": geom,
                    "legs": legs,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "message": None,
                    "attribution": "Road routing © OSRM / OpenStreetMap contributors",
                }
                _route_cache.set(cache_key, result, ttl_seconds=self.cache_ttl)
                return result
            except httpx.TimeoutException:
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                logger.warning("OSRM routing timed out")
                return self._unavailable(
                    "unavailable",
                    "Road routing request timed out. Real route geometry is temporarily unavailable.",
                )
            except Exception as exc:
                if isinstance(exc, httpx.RequestError) and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                logger.warning("OSRM routing failed: %s", type(exc).__name__)
                return self._unavailable(
                    "error",
                    "Road routing service is currently unavailable. No fake road route generated.",
                )
        return self._unavailable("unavailable", "OSRM routing unavailable after retry.")

    def get_road_route_optimized(
        self, stops: list[tuple[float, float]], *, profile: str = "driving"
    ) -> dict[str, Any]:
        """Compute an optimal road-route waypoint order using OSRM /trip/v1 (falls back to /route/v1)."""
        if len(stops) < 3:
            res = self.get_road_route(stops, profile=profile)
            res["waypoint_order"] = list(range(len(stops)))
            return res

        for lat, lon in stops:
            if not is_valid_coord(lat, lon):
                return self._unavailable(
                    "error",
                    "One or more stop coordinates are invalid (latitude/longitude out of bounds).",
                )

        if profile not in ("driving", "walking", "cycling"):
            profile = "driving"

        capped = stops[:25]
        coord_str = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in capped)
        url = f"{self.base_url}/trip/v1/{profile}/{coord_str}"
        params = {
            "source": "first",
            "roundtrip": "false",
            "overview": "full",
            "geometries": "geojson",
        }
        headers = {"User-Agent": self.user_agent}
        try:
            if self._http_client is not None:
                resp = self._http_client.get(
                    url, params=params, headers=headers, timeout=self.timeout
                )
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") == "Ok" and data.get("trips"):
                trip = data["trips"][0]
                geom = trip.get("geometry")
                if geom and geom.get("type") == "LineString" and geom.get("coordinates"):
                    waypoints = data.get("waypoints") or []
                    order = [
                        idx
                        for idx, _wp in sorted(
                            enumerate(waypoints),
                            key=lambda pair: int(pair[1].get("waypoint_index", pair[0])),
                        )
                    ]
                    legs = [
                        {
                            "leg_index": idx,
                            "distance_km": round(float(leg.get("distance", 0.0)) / 1000.0, 2),
                            "duration_minutes": max(1, round(float(leg.get("duration", 0.0)) / 60.0)),
                        }
                        for idx, leg in enumerate(trip.get("legs") or [])
                    ]
                    return {
                        "status": "available",
                        "available": True,
                        "provider": "osrm",
                        "profile": profile,
                        "distance_type": "road",
                        "distance_km": round(float(trip["distance"]) / 1000.0, 2),
                        "duration_minutes": max(1, round(float(trip["duration"]) / 60.0)),
                        "geometry": geom,
                        "legs": legs,
                        "waypoint_order": order,
                        "optimized": True,
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                        "message": None,
                        "attribution": "Road routing © OSRM / OpenStreetMap contributors",
                    }
        except Exception as exc:
            logger.warning("OSRM /trip optimization unavailable (%s); falling back to /route", type(exc).__name__)

        fallback = self.get_road_route(capped, profile=profile)
        fallback["waypoint_order"] = list(range(len(capped)))
        fallback["optimized"] = False
        return fallback
