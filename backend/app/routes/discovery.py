"""Discovery endpoints: ambiguous geocoding search, Hidden Gems, and alternative destinations."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from app.ai.base import LLMClient
from app.deps import provide_llm_client
from app.routes.trips import provide_places_client
from app.services.discovery import discover_hidden_gems
from app.services.places import PlacesClient

router = APIRouter(prefix="/api/discovery", tags=["discovery"])


@router.get("/geocode", summary="Search real destination coordinates via OpenStreetMap Nominatim")
def geocode_search(
    q: str = Query(..., min_length=2, max_length=120, description="City or place name"),
    limit: int = Query(default=5, ge=1, le=10),
    places_client: PlacesClient = Depends(provide_places_client),
) -> dict[str, Any]:
    candidates = places_client.geocode_candidates(q, limit=limit)
    return {
        "query": q.strip(),
        "status": "available" if candidates else "unavailable",
        "provider": "nominatim",
        "count": len(candidates),
        "candidates": candidates,
        "attribution": "© OpenStreetMap contributors",
        "message": None
        if candidates
        else "No verified locations found for this query (or geocoding service unavailable).",
    }


@router.get("/hidden-gems", summary="Discover verified OSM places and AI-suggested hidden gems")
def hidden_gems(
    destination: str = Query(..., min_length=2, max_length=100),
    interests: str = Query(default="culture,food", max_length=200),
    places_client: PlacesClient = Depends(provide_places_client),
    llm_client: LLMClient = Depends(provide_llm_client),
) -> dict[str, Any]:
    interest_list = [i.strip().lower() for i in interests.split(",") if i.strip()]
    return discover_hidden_gems(destination, interest_list, places_client, llm_client)
