"""Hidden Gems and alternative destinations discovery service.

Clearly separates verified OSM POIs from AI-suggested recommendations.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.ai.base import LLMClient, LLMError, LLMQuotaError
from app.ai.mock import MockLLMClient
from app.ai.mock import _base_coords
from app.services.places import PlacesClient
from app.services.planner import extract_json_object

logger = logging.getLogger(__name__)


def discover_hidden_gems(
    destination: str,
    interests: list[str],
    places_client: PlacesClient,
    llm_client: LLMClient,
    *,
    fallback_client: LLMClient | None = None,
) -> dict[str, Any]:
    """Return verified OSM POIs separately from AI-suggested hidden gems & alternatives."""
    geo = places_client.geocode(destination)
    if geo:
        lat, lon = float(geo["latitude"]), float(geo["longitude"])
        verified_pois = places_client.search_pois(lat, lon, radius_m=5000, limit=8)
        places_status = "available" if verified_pois else "no_results"
    else:
        lat, lon = _base_coords(destination)
        verified_pois = []
        places_status = "unavailable"

    fallback = fallback_client or MockLLMClient()
    active_client = llm_client
    fallback_message: str | None = None

    try:
        raw = active_client.generate_hidden_gems_json(destination, interests)
        ai_data = json.loads(extract_json_object(raw))
    except (LLMQuotaError, LLMError, json.JSONDecodeError) as exc:
        logger.warning("Discovery AI fallback to mock: %s", exc)
        fallback_message = (
            f"'{active_client.provider_name}' unavailable; showing mock AI suggestions."
        )
        active_client = fallback
        raw = active_client.generate_hidden_gems_json(destination, interests)
        ai_data = json.loads(extract_json_object(raw))

    # Enforce honest source labelling on AI output
    ai_gems = []
    for item in ai_data.get("hidden_gems", []):
        ai_gems.append({**item, "source": "ai_suggested"})
    alternatives = []
    for item in ai_data.get("alternative_destinations", []):
        alternatives.append({**item, "source": "ai_suggested"})

    return {
        "destination": destination,
        "coordinates": {"latitude": lat, "longitude": lon, "source": "verified" if geo else "ai_suggested"},
        "verified_places_status": places_status,
        "verified_places": verified_pois,
        "ai_hidden_gems": ai_gems,
        "alternative_destinations": alternatives,
        "provider_used": active_client.provider_name,
        "fallback_message": fallback_message,
    }
