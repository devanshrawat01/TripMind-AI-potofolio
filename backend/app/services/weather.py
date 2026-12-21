"""Open-Meteo weather forecast client (zero-key) with caching and graceful fallbacks."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import date, timedelta
from typing import Any

import httpx

from app.config import get_settings
from app.services.cache import TTLCache

logger = logging.getLogger(__name__)
_weather_cache = TTLCache(default_ttl_seconds=3600)

WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Moderate snow",
    80: "Rain showers",
    81: "Heavy rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


class WeatherClient(ABC):
    @abstractmethod
    def get_daily_forecast(
        self, latitude: float, longitude: float, start_date: date, end_date: date
    ) -> dict[str, Any]:
        """Return dict with keys: available (bool), source (str), message (str|None), days (list)."""


class OpenMeteoClient(WeatherClient):
    """Calls Open-Meteo free forecast API (supports ~16 days ahead)."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        settings = get_settings()
        self.base_url = settings.open_meteo_base_url.rstrip("/")
        self.timeout = settings.external_api_timeout_seconds
        self._http_client = http_client

    def get_daily_forecast(
        self, latitude: float, longitude: float, start_date: date, end_date: date
    ) -> dict[str, Any]:
        today = date.today()
        max_forecast_date = today + timedelta(days=15)
        if start_date > max_forecast_date or end_date < today:
            return {
                "available": False,
                "source": "open-meteo",
                "message": (
                    "Live forecast is only available up to 16 days ahead. "
                    "Weather shown as unavailable for these dates."
                ),
                "days": [],
            }

        clamped_start = max(start_date, today)
        clamped_end = min(end_date, max_forecast_date)
        cache_key = f"{round(latitude, 2)}:{round(longitude, 2)}:{clamped_start}:{clamped_end}"
        cached = _weather_cache.get(cache_key)
        if cached is not None:
            return cached

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "start_date": clamped_start.isoformat(),
            "end_date": clamped_end.isoformat(),
        }

        try:
            if self._http_client is not None:
                resp = self._http_client.get(
                    f"{self.base_url}/forecast", params=params, timeout=self.timeout
                )
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(f"{self.base_url}/forecast", params=params)
            resp.raise_for_status()
            data = resp.json()
            daily = data.get("daily") or {}
            dates = daily.get("time") or []
            codes = daily.get("weathercode") or []
            tmax = daily.get("temperature_2m_max") or []
            tmin = daily.get("temperature_2m_min") or []
            rain_prob = daily.get("precipitation_probability_max") or []

            days: list[dict[str, Any]] = []
            for idx, d_str in enumerate(dates):
                code = int(codes[idx]) if idx < len(codes) and codes[idx] is not None else 0
                prob = int(rain_prob[idx]) if idx < len(rain_prob) and rain_prob[idx] is not None else 0
                high = float(tmax[idx]) if idx < len(tmax) and tmax[idx] is not None else 0.0
                low = float(tmin[idx]) if idx < len(tmin) and tmin[idx] is not None else 0.0
                is_rainy = prob >= 50 or code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95)
                is_extreme_heat = high >= 40.0
                days.append(
                    {
                        "date": d_str,
                        "condition": WMO_CODES.get(code, "Mixed weather"),
                        "weather_code": code,
                        "temp_max_c": round(high, 1),
                        "temp_min_c": round(low, 1),
                        "rain_probability": prob,
                        "is_rainy": is_rainy,
                        "is_extreme_heat": is_extreme_heat,
                        "source": "verified",
                    }
                )

            result = {
                "available": bool(days),
                "source": "open-meteo",
                "message": (
                    "Partial forecast returned (remaining trip dates are beyond 16-day window)."
                    if end_date > max_forecast_date
                    else None
                ),
                "days": days,
            }
            _weather_cache.set(cache_key, result)
            return result
        except Exception as exc:
            logger.warning("Open-Meteo unavailable: %s", type(exc).__name__)
            return {
                "available": False,
                "source": "open-meteo",
                "message": "Live weather source is currently unavailable. No fake forecast shown.",
                "days": [],
            }
