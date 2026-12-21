"""Prompt template for the AI Travel Companion patch editor."""

from __future__ import annotations

from app.schemas import Itinerary, TripRequest


def build_companion_prompt(
    request: TripRequest,
    itinerary: Itinerary,
    instruction: str,
) -> str:
    return f"""You are TripMind AI Travel Companion. Modify the EXISTING itinerary using minimal patch operations — do NOT regenerate the whole trip.

Return ONLY valid JSON matching this exact schema:
{{
  "assistant_message": "Short friendly explanation of what you changed.",
  "operations": [
    {{
      "op": "add|remove|move|replace",
      "day_number": 1,
      "target_day_number": null,
      "activity_id": "existing activity id for remove/move/replace, or null for add",
      "reason": "short reason",
      "activity": {{
        "id": "unique-id",
        "name": "Place name",
        "category": "sightseeing|food|nature|culture|shopping|adventure|nightlife|relaxation|transit",
        "description": "Short description",
        "start_time": "17:00",
        "end_time": "18:30",
        "duration_minutes": 90,
        "estimated_cost_inr": 300,
        "cost_label": "estimate",
        "latitude": 26.92,
        "longitude": 75.82,
        "is_outdoor": false,
        "source": "ai_suggested",
        "tips": "Short tip"
      }}
    }}
  ]
}}

Rules:
- For "remove": set activity_id and day_number; set activity=null.
- For "move": set activity_id, day_number (source), target_day_number (dest); set activity=null.
- For "add": set day_number and a complete activity object with realistic coords near {request.destination}.
- For "replace": set day_number, activity_id (old), and complete replacement activity object.
- Keep all times between 08:00 and 21:00. All costs are INR estimates.

Destination: {request.destination} | Travelers: {request.travelers} | Budget tier: {request.budget_tier}
User instruction: {instruction}

Current itinerary:
{itinerary.model_dump_json()}
"""
