"""Open-Meteo weather client (zero-key) with current weather, wind, caching & honest states."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx

from app.config import get_settings
from app.services.cache import TTLCache
from app.services.routing import is_valid_coord

logger = logging.getLogger(__name__)
_weather_cache = TTLCache(default_ttl_seconds=1800)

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
    75: "Heavy snow",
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
        """Return dict with available, status, current, days, last_updated, source, message."""


class OpenMeteoClient(WeatherClient):
    """Calls Open-Meteo free forecast API (supports current + up to 16-day forecast)."""

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        settings = get_settings()
        self.base_url = settings.open_meteo_base_url.rstrip("/")
        self.timeout = settings.external_api_timeout_seconds
        self.max_retries = settings.external_api_max_retries
        self.cache_ttl = min(settings.cache_ttl_seconds, 1800)
        self._http_client = http_client

    def _unavailable(self, status: str, message: str) -> dict[str, Any]:
        return {
            "available": False,
            "status": status,
            "source": "open-meteo",
            "forecast_type": "unavailable",
            "current": None,
            "days": [],
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "message": message,
        }

    def get_daily_forecast(
        self, latitude: float, longitude: float, start_date: date, end_date: date
    ) -> dict[str, Any]:
        if not is_valid_coord(latitude, longitude):
            return self._unavailable("error", "Invalid destination coordinates for weather lookup.")

        today = date.today()
        max_forecast_date = today + timedelta(days=15)
        if start_date > max_forecast_date or end_date < today:
            return self._unavailable(
                "unavailable",
                "Forecast data is not yet available for these dates (Open-Meteo covers up to 16 days ahead).",
            )

        clamped_start = max(start_date, today)
        clamped_end = min(end_date, max_forecast_date)
        cache_key = f"{round(latitude, 2)}:{round(longitude, 2)}:{clamped_start}:{clamped_end}"
        cached = _weather_cache.get(cache_key)
        if cached is not None:
            return cached

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,precipitation",
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,wind_speed_10m_max"
            ),
            "timezone": "auto",
            "start_date": clamped_start.isoformat(),
            "end_date": clamped_end.isoformat(),
        }

        import time

        data: dict[str, Any] | None = None
        for attempt in range(self.max_retries + 1):
            try:
                if self._http_client is not None:
                    resp = self._http_client.get(
                        f"{self.base_url}/forecast", params=params, timeout=self.timeout
                    )
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        resp = client.get(f"{self.base_url}/forecast", params=params)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                data = resp.json()
                break
            except httpx.TimeoutException:
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                logger.warning("Open-Meteo request timed out")
                return self._unavailable(
                    "unavailable",
                    "Weather service timed out. No fake forecast is shown.",
                )
            except Exception as exc:
                if isinstance(exc, httpx.RequestError) and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                logger.warning("Open-Meteo unavailable: %s", type(exc).__name__)
                return self._unavailable(
                    "error",
                    "Live weather source is currently unavailable. No fake forecast is shown.",
                )

        if not data:
            return self._unavailable("error", "Empty response from Open-Meteo.")

        try:

            # Parse real current weather block when provided
            current_raw = data.get("current") or {}
            current: dict[str, Any] | None = None
            if "temperature_2m" in current_raw:
                cur_code = int(current_raw.get("weather_code", 0) or 0)
                current = {
                    "temperature_c": round(float(current_raw["temperature_2m"]), 1),
                    "wind_speed_kmh": round(float(current_raw.get("wind_speed_10m") or 0.0), 1),
                    "humidity_pct": current_raw.get("relative_humidity_2m"),
                    "precipitation_mm": float(current_raw.get("precipitation") or 0.0),
                    "weather_code": cur_code,
                    "condition": WMO_CODES.get(cur_code, "Mixed weather"),
                    "time": current_raw.get("time"),
                    "forecast_type": "current",
                    "source": "verified",
                }

            daily = data.get("daily") or {}
            dates = daily.get("time") or []
            codes = daily.get("weather_code") or daily.get("weathercode") or []
            tmax = daily.get("temperature_2m_max") or []
            tmin = daily.get("temperature_2m_min") or []
            rain_prob = daily.get("precipitation_probability_max") or []
            wind_max = daily.get("wind_speed_10m_max") or []

            days: list[dict[str, Any]] = []
            for idx, d_str in enumerate(dates):
                code = int(codes[idx]) if idx < len(codes) and codes[idx] is not None else 0
                prob = int(rain_prob[idx]) if idx < len(rain_prob) and rain_prob[idx] is not None else 0
                high = float(tmax[idx]) if idx < len(tmax) and tmax[idx] is not None else 0.0
                low = float(tmin[idx]) if idx < len(tmin) and tmin[idx] is not None else 0.0
                wind = float(wind_max[idx]) if idx < len(wind_max) and wind_max[idx] is not None else None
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
                        "wind_speed_max_kmh": round(wind, 1) if wind is not None else None,
                        "is_rainy": is_rainy,
                        "is_extreme_heat": is_extreme_heat,
                        "forecast_type": "forecast",
                        "source": "verified",
                    }
                )

            is_partial = end_date > max_forecast_date or start_date < today
            result = {
                "available": bool(days),
                "status": "partial" if (days and is_partial) else ("available" if days else "unavailable"),
                "source": "open-meteo",
                "forecast_type": "forecast",
                "current": current,
                "days": days,
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "message": (
                    "Partial forecast returned: some trip dates are outside Open-Meteo's 16-day forecast window."
                    if (days and is_partial)
                    else None
                ),
            }
            _weather_cache.set(cache_key, result, ttl_seconds=self.cache_ttl)
            return result
        except httpx.TimeoutException:
            logger.warning("Open-Meteo request timed out")
            return self._unavailable(
                "unavailable",
                "Weather service timed out. No fake forecast is shown.",
            )
        except Exception as exc:
            logger.warning("Open-Meteo unavailable: %s", type(exc).__name__)
            return self._unavailable(
                "error",
                "Live weather source is currently unavailable. No fake forecast is shown.",
            )
