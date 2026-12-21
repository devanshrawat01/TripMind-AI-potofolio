"""Prompt template for Hidden Gems and alternative destinations discovery."""

from __future__ import annotations


def build_discovery_prompt(destination: str, interests: list[str]) -> str:
    focus = ", ".join(interests[:4]) if interests else "culture, food, nature"
    return f"""You are TripMind AI. Suggest 4 genuine lesser-known hidden gems in or near {destination} and 3 quieter alternative destinations with a similar vibe.
User interests: {focus}.

Return ONLY valid JSON matching:
{{
  "hidden_gems": [
    {{
      "name": "string",
      "category": "sightseeing|food|nature|culture|shopping",
      "why_special": "short sentence",
      "best_time": "Morning / Sunset / etc",
      "estimated_cost_inr": 250,
      "source": "ai_suggested"
    }}
  ],
  "alternative_destinations": [
    {{
      "name": "City, State/Country",
      "vibe": "short vibe description",
      "why_consider": "why it's a good alternative",
      "source": "ai_suggested"
    }}
  ]
}}
"""
