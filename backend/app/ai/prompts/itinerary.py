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
            "\nVerified OpenStreetMap places near destination (mark source='verified' ONLY if you use one verbatim):\n"
            f"{json.dumps(short_list)}\n"
        )

    weather_block = f"\nWeather context: {weather_hint}\n" if weather_hint else ""
    feedback_block = f"\nIMPORTANT FIX FROM PREVIOUS ATTEMPT: {feedback}\n" if feedback else ""

    return f"""You are TripMind AI, an expert travel planner for India and global trips.
Return ONLY valid JSON (no markdown, no explanation) matching this exact schema:
{{
  "title": "string",
  "destination": "{request.destination}",
  "summary": "string (1-2 sentences)",
  "generated_by": "llm",
  "notice": "AI-suggested itinerary. Verify opening hours and prices before booking.",
  "days": [
    {{
      "day_number": 1,
      "date": "{request.start_date.isoformat()}",
      "theme": "string",
      "activities": [
        {{
          "id": "d1-a1",
          "name": "Real attraction or experience name",
          "category": "sightseeing|food|nature|culture|shopping|adventure|nightlife|relaxation|transit",
          "description": "Short helpful description",
          "start_time": "09:00",
          "end_time": "10:45",
          "duration_minutes": 105,
          "estimated_cost_inr": 300,
          "cost_label": "estimate",
          "latitude": 26.9239,
          "longitude": 75.8267,
          "is_outdoor": true,
          "source": "ai_suggested",
          "tips": "Short practical tip"
        }}
      ]
    }}
  ]
}}

Trip Details:
- Origin: {request.origin}
- Destination: {request.destination}
- Dates: {request.start_date.isoformat()} to {request.end_date.isoformat()} ({request.num_days} days)
- Travelers: {request.travelers}
- Budget (total INR, estimate target): {request.budget_inr}
- Budget tier: {request.budget_tier}
- Pace: {request.pace} (relaxed=3 stops/day, balanced=4 stops/day, packed=5 stops/day)
- Interests: {", ".join(request.interests)}
- Notes: {request.notes or "None"}

Rules:
1. Schedule every activity between 08:30 and 20:30 with realistic 30-45 min travel gaps.
2. Cluster nearby places on the same day to prevent backtracking.
3. Provide realistic latitude/longitude coordinates for {request.destination}.
4. Set "estimated_cost_inr" per person in INR (integers). All costs are estimates.
5. Set "source": "ai_suggested" unless the place comes verbatim from the Verified list below.
{places_block}{weather_block}{feedback_block}"""
