"""Nominatim geocoding and Overpass POI clients with policy-compliant throttling & caching.

Only records genuinely returned by Nominatim/Overpass are marked `source: "verified"`.
"""

from __future__ import annotations

import logging
import threading
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import get_settings
from app.services.cache import TTLCache
from app.services.routing import is_valid_coord

logger = logging.getLogger(__name__)
_geo_cache = TTLCache(default_ttl_seconds=86400)
_poi_cache = TTLCache(default_ttl_seconds=3600)
_throttle_lock = threading.Lock()
_last_nominatim_call = 0.0


def _respect_nominatim_rate_limit(min_interval_seconds: float = 1.1) -> None:
    global _last_nominatim_call
    with _throttle_lock:
        elapsed = time.monotonic() - _last_nominatim_call
        if elapsed < min_interval_seconds:
            time.sleep(min_interval_seconds - elapsed)
        _last_nominatim_call = time.monotonic()


class PlacesClient(ABC):
    @abstractmethod
    def geocode(self, city: str) -> dict[str, Any] | None:
        """Return `{name, latitude, longitude, source}` or None if unavailable."""

    def geocode_candidates(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        """Return multiple matching places for ambiguous city/destination queries."""
        single = self.geocode(query)
        return [single] if single else []

    @abstractmethod
    def search_pois(
        self, latitude: float, longitude: float, *, radius_m: int = 4000, limit: int = 12
    ) -> list[dict[str, Any]]:
        """Return list of real OSM POIs tagged `source: 'verified'`."""


class OSMPlacesClient(PlacesClient):
    """Real OpenStreetMap Nominatim + Overpass implementation."""

    def __init__(self, http_client: httpx.Client | None = None, throttle: bool = True) -> None:
        settings = get_settings()
        self.nominatim_url = settings.nominatim_base_url.rstrip("/")
        self.overpass_url = settings.overpass_base_url
        self.user_agent = settings.geo_user_agent
        self.timeout = settings.external_api_timeout_seconds
        self._http_client = http_client
        self._throttle = throttle

    def geocode_candidates(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        cleaned = query.strip()
        if len(cleaned) < 2:
            return []
        safe_limit = max(1, min(10, limit))
        key = f"geo-list:{cleaned.lower()}:{safe_limit}"
        cached = _geo_cache.get(key)
        if cached is not None:
            return cached

        if self._throttle:
            _respect_nominatim_rate_limit()

        headers = {"User-Agent": self.user_agent}
        params = {
            "q": cleaned,
            "format": "json",
            "limit": safe_limit,
            "addressdetails": 1,
        }

        try:
            if self._http_client is not None:
                resp = self._http_client.get(
                    f"{self.nominatim_url}/search",
                    params=params,
                    headers=headers,
                    timeout=self.timeout,
                )
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(
                        f"{self.nominatim_url}/search", params=params, headers=headers
                    )
            resp.raise_for_status()
            items = resp.json()
            if not isinstance(items, list):
                return []

            results: list[dict[str, Any]] = []
            for item in items:
                lat = item.get("lat")
                lon = item.get("lon")
                if not is_valid_coord(lat, lon):
                    continue
                address = item.get("address") or {}
                results.append(
                    {
                        "name": str(item.get("display_name", cleaned)),
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "type": str(item.get("type") or item.get("class") or "place"),
                        "country": str(address.get("country") or ""),
                        "state": str(address.get("state") or ""),
                        "source": "verified",
                        "attribution": "© OpenStreetMap contributors",
                    }
                )
            _geo_cache.set(key, results)
            return results
        except Exception as exc:
            logger.warning("Nominatim geocoding unavailable for %s: %s", cleaned, type(exc).__name__)
            return []

    def geocode(self, city: str) -> dict[str, Any] | None:
        candidates = self.geocode_candidates(city, limit=1)
        return candidates[0] if candidates else None

    def search_pois(
        self, latitude: float, longitude: float, *, radius_m: int = 4000, limit: int = 12
    ) -> list[dict[str, Any]]:
        if not is_valid_coord(latitude, longitude):
            return []
        key = f"poi:{round(latitude, 2)}:{round(longitude, 2)}:{radius_m}"
        cached = _poi_cache.get(key)
        if cached is not None:
            return cached

        query = f"""
[out:json][timeout:10];
(
  node["tourism"~"attraction|museum|gallery|viewpoint"](around:{radius_m},{latitude},{longitude});
  node["historic"~"monument|fort|palace|memorial"](around:{radius_m},{latitude},{longitude});
  node["leisure"="park"](around:{radius_m},{latitude},{longitude});
);
out body {limit};
"""
        headers = {"User-Agent": self.user_agent}
        try:
            if self._http_client is not None:
                resp = self._http_client.post(
                    self.overpass_url,
                    data={"data": query},
                    headers=headers,
                    timeout=self.timeout,
                )
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        self.overpass_url, data={"data": query}, headers=headers
                    )
            resp.raise_for_status()
            elements = resp.json().get("elements") or []
            pois: list[dict[str, Any]] = []
            seen_names: set[str] = set()
            for el in elements:
                tags = el.get("tags") or {}
                name = str(tags.get("name") or "").strip()
                lat, lon = el.get("lat"), el.get("lon")
                if not name or name.lower() in seen_names or not is_valid_coord(lat, lon):
                    continue
                seen_names.add(name.lower())
                tourism = tags.get("tourism", "")
                is_indoor = tourism in ("museum", "gallery")
                category = (
                    "culture"
                    if is_indoor
                    else ("nature" if tags.get("leisure") == "park" else "sightseeing")
                )
                pois.append(
                    {
                        "name": name,
                        "category": category,
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "is_outdoor": not is_indoor,
                        "source": "verified",
                        "osm_id": el.get("id"),
                        "attribution": "© OpenStreetMap contributors",
                    }
                )
                if len(pois) >= limit:
                    break
            _poi_cache.set(key, pois)
            return pois
        except Exception as exc:
            logger.warning("Overpass POI search unavailable: %s", type(exc).__name__)
            return []
