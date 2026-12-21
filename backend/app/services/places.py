"""Nominatim geocoding (forward + reverse) and multi-category Overpass POI client.

Includes policy-compliant throttling, bounded retries, mirror failover, deduplication,
and TTL caching. Only records genuinely returned by OpenStreetMap are marked `source: "verified"`.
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
_reverse_cache = TTLCache(default_ttl_seconds=86400)
_poi_cache = TTLCache(default_ttl_seconds=3600)
_throttle_lock = threading.Lock()
_last_nominatim_call = 0.0

CATEGORY_FILTERS: dict[str, list[str]] = {
    "attraction": [
        'node["tourism"~"attraction|museum|gallery|viewpoint"](around:{r},{lat},{lon});',
        'node["historic"~"monument|fort|palace|memorial"](around:{r},{lat},{lon});',
    ],
    "park": ['node["leisure"="park"](around:{r},{lat},{lon});'],
    "restaurant": ['node["amenity"~"restaurant|cafe"](around:{r},{lat},{lon});'],
    "hotel": ['node["tourism"~"hotel|guest_house|hostel"](around:{r},{lat},{lon});'],
    "hospital": ['node["amenity"~"hospital|clinic"](around:{r},{lat},{lon});'],
    "fuel": ['node["amenity"="fuel"](around:{r},{lat},{lon});'],
}

DEFAULT_CATEGORIES = ("attraction", "park")


def _respect_nominatim_rate_limit(min_interval_seconds: float = 1.1) -> None:
    global _last_nominatim_call
    with _throttle_lock:
        elapsed = time.monotonic() - _last_nominatim_call
        if elapsed < min_interval_seconds:
            time.sleep(min_interval_seconds - elapsed)
        _last_nominatim_call = time.monotonic()


def _classify_osm_element(tags: dict[str, Any]) -> tuple[str, bool]:
    """Map raw OSM tags to (category, is_outdoor)."""
    tourism = str(tags.get("tourism") or "")
    amenity = str(tags.get("amenity") or "")
    leisure = str(tags.get("leisure") or "")

    if amenity in ("restaurant", "cafe"):
        return "restaurant", False
    if tourism in ("hotel", "guest_house", "hostel"):
        return "hotel", False
    if amenity in ("hospital", "clinic"):
        return "hospital", False
    if amenity == "fuel":
        return "fuel", True
    if leisure == "park":
        return "nature", True
    if tourism in ("museum", "gallery"):
        return "culture", False
    return "sightseeing", True


class PlacesClient(ABC):
    @abstractmethod
    def geocode(self, city: str) -> dict[str, Any] | None:
        """Return `{name, latitude, longitude, source}` or None if unavailable."""

    def geocode_candidates(self, query: str, *, limit: int = 5) -> list[dict[str, Any]]:
        """Return multiple matching places for ambiguous city/destination queries."""
        single = self.geocode(query)
        return [single] if single else []

    def reverse_geocode(self, latitude: float, longitude: float) -> dict[str, Any] | None:
        """Convert coordinates to a human-readable address or None if unavailable."""
        return None

    @abstractmethod
    def search_pois(
        self,
        latitude: float,
        longitude: float,
        *,
        radius_m: int = 4000,
        limit: int = 12,
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return list of real OSM POIs tagged `source: 'verified'`."""


class OSMPlacesClient(PlacesClient):
    """Real OpenStreetMap Nominatim + Overpass implementation (zero API key required)."""

    def __init__(self, http_client: httpx.Client | None = None, throttle: bool = True) -> None:
        settings = get_settings()
        self.nominatim_url = settings.nominatim_base_url.rstrip("/")
        self.overpass_urls = settings.overpass_url_list
        self.user_agent = settings.geo_user_agent
        self.timeout = settings.external_api_timeout_seconds
        self.max_retries = settings.external_api_max_retries
        self.cache_ttl = settings.cache_ttl_seconds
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

        headers = {"User-Agent": self.user_agent}
        params = {
            "q": cleaned,
            "format": "json",
            "limit": safe_limit,
            "addressdetails": 1,
        }

        for attempt in range(self.max_retries + 1):
            if self._throttle:
                _respect_nominatim_rate_limit()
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

                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(1.2 * (attempt + 1))
                    continue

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
                _geo_cache.set(key, results, ttl_seconds=86400 if results else 300)
                return results
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < self.max_retries:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                logger.warning("Nominatim geocoding unavailable for %s: %s", cleaned, type(exc).__name__)
                return []
            except Exception as exc:
                logger.warning("Nominatim geocoding error for %s: %s", cleaned, type(exc).__name__)
                return []
        return []

    def geocode(self, city: str) -> dict[str, Any] | None:
        candidates = self.geocode_candidates(city, limit=1)
        return candidates[0] if candidates else None

    def reverse_geocode(self, latitude: float, longitude: float) -> dict[str, Any] | None:
        if not is_valid_coord(latitude, longitude):
            return None
        key = f"rev:{round(float(latitude), 4)}:{round(float(longitude), 4)}"
        cached = _reverse_cache.get(key)
        if cached is not None:
            return cached

        headers = {"User-Agent": self.user_agent}
        params = {
            "lat": round(float(latitude), 6),
            "lon": round(float(longitude), 6),
            "format": "json",
            "addressdetails": 1,
        }

        for attempt in range(self.max_retries + 1):
            if self._throttle:
                _respect_nominatim_rate_limit()
            try:
                if self._http_client is not None:
                    resp = self._http_client.get(
                        f"{self.nominatim_url}/reverse",
                        params=params,
                        headers=headers,
                        timeout=self.timeout,
                    )
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        resp = client.get(
                            f"{self.nominatim_url}/reverse", params=params, headers=headers
                        )

                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(1.2 * (attempt + 1))
                    continue

                resp.raise_for_status()
                data = resp.json()
                if not isinstance(data, dict) or data.get("error"):
                    return None
                address = data.get("address") or {}
                city = (
                    address.get("city")
                    or address.get("town")
                    or address.get("village")
                    or address.get("state_district")
                    or ""
                )
                result = {
                    "display_name": str(data.get("display_name") or ""),
                    "city": str(city),
                    "state": str(address.get("state") or ""),
                    "country": str(address.get("country") or ""),
                    "latitude": float(data.get("lat", latitude)),
                    "longitude": float(data.get("lon", longitude)),
                    "source": "verified",
                    "attribution": "© OpenStreetMap contributors",
                }
                _reverse_cache.set(key, result, ttl_seconds=86400)
                return result
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                if attempt < self.max_retries:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                logger.warning("Nominatim reverse geocode unavailable: %s", type(exc).__name__)
                return None
            except Exception as exc:
                logger.warning("Nominatim reverse geocode error: %s", type(exc).__name__)
                return None
        return None

    def search_pois(
        self,
        latitude: float,
        longitude: float,
        *,
        radius_m: int = 4000,
        limit: int = 12,
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        if not is_valid_coord(latitude, longitude):
            return []
        safe_limit = max(1, min(30, limit))
        safe_radius = max(200, min(15000, radius_m))
        selected = [
            c.strip().lower()
            for c in (categories or list(DEFAULT_CATEGORIES))
            if c and c.strip().lower() in CATEGORY_FILTERS
        ]
        if not selected:
            selected = list(DEFAULT_CATEGORIES)
        selected_key = ",".join(sorted(set(selected)))

        key = f"poi:{round(latitude, 2)}:{round(longitude, 2)}:{safe_radius}:{safe_limit}:{selected_key}"
        cached = _poi_cache.get(key)
        if cached is not None:
            return cached

        clauses: list[str] = []
        for cat in sorted(set(selected)):
            for tmpl in CATEGORY_FILTERS[cat]:
                clauses.append(f"  {tmpl.format(r=safe_radius, lat=latitude, lon=longitude)}")

        # Fetch extra rows to skip unnamed/1-char nodes while staying gentle on public Overpass
        overpass_query = (
            "[out:json][timeout:12];\n(\n"
            + "\n".join(clauses)
            + f"\n);\nout body {min(80, safe_limit * 4)};\n"
        )
        headers = {"User-Agent": self.user_agent}

        for endpoint in self.overpass_urls:
            try:
                if self._http_client is not None:
                    resp = self._http_client.post(
                        endpoint,
                        data={"data": overpass_query},
                        headers=headers,
                        timeout=self.timeout,
                    )
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        resp = client.post(
                            endpoint, data={"data": overpass_query}, headers=headers
                        )

                if resp.status_code in (429, 500, 502, 503, 504):
                    logger.warning(
                        "Overpass mirror %s returned HTTP %s; trying next",
                        endpoint,
                        resp.status_code,
                    )
                    continue
                resp.raise_for_status()

                try:
                    payload = resp.json()
                except ValueError:
                    logger.warning(
                        "Overpass mirror %s returned non-JSON payload; trying next", endpoint
                    )
                    continue

                elements = payload.get("elements") or []
                pois: list[dict[str, Any]] = []
                seen_names: set[str] = set()
                seen_ids: set[Any] = set()
                for el in elements:
                    osm_id = el.get("id")
                    if osm_id is not None and osm_id in seen_ids:
                        continue
                    tags = el.get("tags") or {}
                    name = str(tags.get("name:en") or tags.get("name") or "").strip()
                    lat, lon = el.get("lat"), el.get("lon")
                    # Filter out unnamed or garbage 1-character nodes (e.g., "M")
                    if len(name) < 2 or name.lower() in seen_names or not is_valid_coord(lat, lon):
                        continue
                    seen_names.add(name.lower())
                    if osm_id is not None:
                        seen_ids.add(osm_id)
                    category, is_outdoor = _classify_osm_element(tags)
                    pois.append(
                        {
                            "name": name,
                            "category": category,
                            "latitude": float(lat),
                            "longitude": float(lon),
                            "is_outdoor": is_outdoor,
                            "source": "verified",
                            "osm_id": osm_id,
                            "provider_endpoint": endpoint,
                            "attribution": "© OpenStreetMap contributors",
                        }
                    )
                    if len(pois) >= safe_limit:
                        break
                _poi_cache.set(key, pois, ttl_seconds=self.cache_ttl)
                return pois
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                logger.warning(
                    "Overpass mirror %s failed (%s); trying next", endpoint, type(exc).__name__
                )
                continue
            except Exception as exc:
                logger.warning(
                    "Overpass POI search error on %s: %s", endpoint, type(exc).__name__
                )
                continue

        logger.warning("All configured Overpass mirrors failed or were unavailable.")
        return []
