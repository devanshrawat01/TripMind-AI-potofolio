"""Dynamic Trip Adaptation service using real weather forecasts."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.schemas import Activity, Itinerary
from app.services.weather import WeatherClient

INDOOR_ALTERNATIVES = [
    ("Local Heritage Museum", "culture", "Indoor museum visit to stay dry/cool."),
    ("Artisan Craft Gallery & Workshop", "culture", "Explore local art indoors."),
    ("Traditional Regional Cafe & Culinary Tasting", "food", "Cozy indoor food stop."),
    ("Historic Covered Bazaar", "shopping", "Browse covered stalls comfortably."),
]


def adapt_itinerary_for_weather(
    itinerary: Itinerary,
    weather_client: WeatherClient,
    *,
    latitude: float,
    longitude: float,
    start_date: date,
    end_date: date,
) -> tuple[Itinerary, dict[str, Any], list[dict[str, Any]]]:
    """Flag outdoor activities on rainy or extreme-heat days and swap indoor options."""
    forecast = weather_client.get_daily_forecast(latitude, longitude, start_date, end_date)
    if not forecast.get("available"):
        return itinerary, forecast, []

    day_weather = {d["date"]: d for d in forecast.get("days", [])}
    adapted = itinerary.model_copy(deep=True)
    adaptations: list[dict[str, Any]] = []
    alt_idx = 0

    for day in adapted.days:
        w = day_weather.get(day.date.isoformat())
        if not w:
            continue
        day.weather_note = (
            f"{w['condition']} ({w['temp_min_c']}°C–{w['temp_max_c']}°C, "
            f"rain chance {w['rain_probability']}%)"
        )
        if not (w.get("is_rainy") or w.get("is_extreme_heat")):
            continue

        reason = (
            f"Rain expected ({w['rain_probability']}% chance)"
            if w.get("is_rainy")
            else f"Extreme heat expected ({w['temp_max_c']}°C)"
        )
        new_acts: list[Activity] = []
        for act in day.activities:
            if act.is_outdoor:
                alt_name, alt_cat, alt_desc = INDOOR_ALTERNATIVES[alt_idx % len(INDOOR_ALTERNATIVES)]
                alt_idx += 1
                replacement = act.model_copy(
                    update={
                        "id": f"{act.id}-indoor",
                        "name": f"{alt_name} ({itinerary.destination})",
                        "category": alt_cat,
                        "description": f"{alt_desc} Suggested indoor swap because: {reason}.",
                        "is_outdoor": False,
                        "source": "ai_suggested",
                        "tips": f"Swapped from outdoor '{act.name}' due to weather forecast.",
                    }
                )
                new_acts.append(replacement)
                adaptations.append(
                    {
                        "day_number": day.day_number,
                        "date": day.date.isoformat(),
                        "reason": reason,
                        "replaced_activity": act.name,
                        "suggested_indoor": replacement.name,
                        "source": "ai_suggested",
                    }
                )
            else:
                new_acts.append(act)
        day.activities = new_acts

    return adapted, forecast, adaptations
