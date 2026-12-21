"""Prompt template for generating a new structured itinerary JSON."""

from __future__ import annotations

import json
from typing import Any

from app.schemas import TripRequest


def build_itinerary_prompt(
    request: TripRequest,
    *,
    verified_places: list[dict[str, Any]] | None = None,
    weather_hint: str | None = None,
    feedback: str | None = None,
) -> str:
    places_block = ""
    if verified_places:
        short_list = [
            {
                "name": p.get("name"),
                "latitude": p.get("latitude"),
                "longitude": p.get("longitude"),
                "is_outdoor": p.get("is_outdoor", True),
            }
            for p in verified_places[:12]
        ]
        places_block = (
            "\nVerified OpenStreetMap places near destination "
            "(mark source='verified' ONLY if you use one verbatim):\n"
            f"{json.dumps(short_list)}\n"
        )

    weather_block = f"\nWeather context: {weather_hint}\n" if weather_hint else ""
    feedback_block = f"\nIMPORTANT FIX FROM PREVIOUS ATTEMPT: {feedback}\n" if feedback else ""

    return f"""You are TripMind AI, an expert, honest travel planner.
Return ONLY valid JSON matching the structured Itinerary schema.

Trip Details:
- Starting location: {request.origin}
- Destination: {request.destination}
- Dates: {request.start_date.isoformat()} to {request.end_date.isoformat()} ({request.num_days} days)
- Travelers: {request.travelers}
- Total budget target (INR, estimate): {request.budget_inr}
- Budget tier: {request.budget_tier}
- Pace: {request.pace} (relaxed=3 stops/day, balanced=4 stops/day, packed=5 stops/day)
- Interests: {", ".join(request.interests)}
- Accommodation preference: {request.accommodation_preference or "Standard for budget tier"}
- Transportation preference: {request.transport_preference or "Mix of convenient local transport"}
- Extra notes: {request.notes or "None"}

Strict Honesty & Quality Rules:
1. Schedule every activity between 08:30 and 20:30 with realistic 30-45 min travel gaps.
2. Cluster nearby places on the same day to prevent backtracking.
3. Provide realistic latitude/longitude coordinates for {request.destination}.
4. Include `suggested_location` on each activity and `meal_suggestion`, `accommodation_suggestion`, `travel_suggestion`, `travel_notes` on each day.
5. Set `estimated_cost_inr` per person in INR as an estimate (`cost_label`: "estimate"). Never claim confirmed ticket prices or hotel availability.
6. Set `source`: "ai_suggested" unless the place comes verbatim from the Verified OpenStreetMap list below.
{places_block}{weather_block}{feedback_block}"""
