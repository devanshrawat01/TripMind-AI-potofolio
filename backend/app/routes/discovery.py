"""Discovery endpoints: forward/reverse geocoding, nearby POIs, weather, OSRM routes, hidden gems."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.ai.base import LLMClient
from app.deps import provide_llm_client
from app.routes.trips import (
    provide_places_client,
    provide_routing_client,
    provide_weather_client,
)
from app.services.discovery import discover_hidden_gems
from app.services.places import PlacesClient
from app.services.routing import RoutingClient, is_valid_coord
from app.services.weather import WeatherClient

router = APIRouter(prefix="/api/discovery", tags=["discovery"])


class RouteStopInput(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    label: str | None = Field(default=None, max_length=120)


class PublicRouteRequest(BaseModel):
    stops: list[RouteStopInput] = Field(..., min_length=2, max_length=25)
    profile: str = Field(default="driving", pattern="^(driving|walking|cycling)$")
    optimize_order: bool = False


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


@router.get("/reverse-geocode", summary="Convert coordinates to a real address via Nominatim")
def reverse_geocode_lookup(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    places_client: PlacesClient = Depends(provide_places_client),
) -> dict[str, Any]:
    if not is_valid_coord(lat, lon):
        return {
            "status": "error",
            "available": False,
            "provider": "nominatim",
            "location": None,
            "message": "Invalid latitude or longitude.",
        }
    loc = places_client.reverse_geocode(lat, lon)
    return {
        "status": "available" if loc else "unavailable",
        "available": bool(loc),
        "provider": "nominatim",
        "location": loc,
        "attribution": "© OpenStreetMap contributors",
        "message": None if loc else "Address lookup unavailable for these coordinates.",
    }


@router.get("/nearby", summary="Find real nearby places via OpenStreetMap Overpass (with failover)")
def nearby_places(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_m: int = Query(default=3500, ge=200, le=15000),
    categories: str = Query(
        default="attraction,restaurant,hotel,park",
        description="Comma-separated: attraction,restaurant,hotel,hospital,fuel,park",
    ),
    limit: int = Query(default=15, ge=1, le=30),
    places_client: PlacesClient = Depends(provide_places_client),
) -> dict[str, Any]:
    cat_list = [c.strip().lower() for c in categories.split(",") if c.strip()]
    pois = places_client.search_pois(
        lat, lon, radius_m=radius_m, limit=limit, categories=cat_list
    )
    return {
        "status": "available" if pois else "unavailable",
        "available": bool(pois),
        "provider": "overpass",
        "count": len(pois),
        "places": pois,
        "attribution": "© OpenStreetMap contributors",
        "message": None
        if pois
        else "No verified nearby places returned (public Overpass mirrors may be busy).",
    }


@router.get("/weather", summary="Fetch live Open-Meteo current weather and multi-day forecast")
def discovery_weather(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    days: int = Query(default=7, ge=1, le=16),
    weather_client: WeatherClient = Depends(provide_weather_client),
) -> dict[str, Any]:
    today = date.today()
    end = today + timedelta(days=days - 1)
    return weather_client.get_daily_forecast(lat, lon, today, end)


@router.post("/route", summary="Compute a real multi-stop / multi-city OSRM road route")
def discovery_route(
    payload: PublicRouteRequest,
    routing_client: RoutingClient = Depends(provide_routing_client),
) -> dict[str, Any]:
    coords = [(s.latitude, s.longitude) for s in payload.stops]
    if payload.optimize_order and hasattr(routing_client, "get_road_route_optimized"):
        return routing_client.get_road_route_optimized(coords, profile=payload.profile)  # type: ignore[attr-defined]
    return routing_client.get_road_route(coords, profile=payload.profile)


@router.get("/hidden-gems", summary="Discover verified OSM places and AI-suggested hidden gems")
def hidden_gems(
    destination: str = Query(..., min_length=2, max_length=100),
    interests: str = Query(default="culture,food", max_length=200),
    places_client: PlacesClient = Depends(provide_places_client),
    llm_client: LLMClient = Depends(provide_llm_client),
) -> dict[str, Any]:
    interest_list = [i.strip().lower() for i in interests.split(",") if i.strip()]
    return discover_hidden_gems(destination, interest_list, places_client, llm_client)
