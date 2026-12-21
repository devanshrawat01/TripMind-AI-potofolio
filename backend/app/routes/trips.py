"""Trip planning, CRUD, Companion, weather adaptation, route optimization, and Phase H routes."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.ai.base import LLMClient
from app.database import get_db
from app.deps import get_current_user, provide_llm_client
from app.models import User
from app.schemas import (
    AdaptTripResponse,
    BudgetCalcRequest,
    BudgetReoptimizeRequest,
    BudgetReport,
    ChecklistItem,
    CheckRequest,
    CompareTripsRequest,
    Itinerary,
    ModifyTripRequest,
    ModifyTripResponse,
    OptimizeRouteRequest,
    OptimizeRouteResponse,
    PaginatedTripsResponse,
    RealityReport,
    ReorderSuggestion,
    TripPlan,
    TripRecordResponse,
    TripRequest,
    TripUpdateRequest,
    TripVersionResponse,
)
from app.services.adaptation import adapt_itinerary_for_weather
from app.services.budget import calculate_budget
from app.services.checklist import generate_packing_checklist
from app.services.companion import modify_itinerary_with_companion
from app.services.compare import compare_two_trips
from app.services.geo import (
    optimize_route_order,
    reschedule_day_times,
    route_distance_km,
    route_travel_minutes,
)
from app.services.places import OSMPlacesClient, PlacesClient
from app.services.planner import generate_trip_plan
from app.services.reality_checker import check_itinerary
from app.services.routing import OSRMRoutingClient, RoutingClient
from app.services.trip_service import (
    append_trip_version,
    delete_owned_trip,
    duplicate_owned_trip,
    enable_share_token,
    get_owned_trip,
    list_trip_versions,
    list_user_trips,
    save_generated_trip,
    serialize_trip,
    update_owned_trip,
)
from app.services.weather import OpenMeteoClient, WeatherClient

router = APIRouter(prefix="/api/trips", tags=["trips"])


def provide_weather_client() -> WeatherClient:
    return OpenMeteoClient()


def provide_places_client() -> PlacesClient:
    return OSMPlacesClient()


def provide_routing_client() -> RoutingClient:
    return OSRMRoutingClient()


def _trip_anchor_coords(itinerary: Itinerary) -> tuple[float, float]:
    for day in itinerary.days:
        if day.activities:
            return day.activities[0].latitude, day.activities[0].longitude
    return 26.9124, 75.7873


# --- Stateless preview endpoints (retained from Step 0) ---


@router.post("/generate", response_model=TripPlan, summary="Generate a trip plan preview (no auth)")
def generate_trip_preview(
    request: TripRequest,
    llm_client: LLMClient = Depends(provide_llm_client),
) -> TripPlan:
    return generate_trip_plan(request, llm_client)


@router.post("/check", response_model=RealityReport, summary="Run Travel Reality Checker on an itinerary")
def check_trip(payload: CheckRequest) -> RealityReport:
    return check_itinerary(payload.itinerary, pace=payload.pace)


@router.post("/budget", response_model=BudgetReport, summary="Compute INR budget estimate for a trip")
def budget_trip(payload: BudgetCalcRequest) -> BudgetReport:
    return calculate_budget(payload.request, payload.itinerary)


# --- Authenticated CRUD endpoints ---


@router.post(
    "",
    response_model=TripRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and save a new trip for the logged-in user",
)
def create_trip(
    request: TripRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm_client: LLMClient = Depends(provide_llm_client),
    places_client: PlacesClient = Depends(provide_places_client),
    weather_client: WeatherClient = Depends(provide_weather_client),
) -> TripRecordResponse:
    verified_places: list[dict[str, Any]] = []
    weather_days: list[dict[str, Any]] = []

    geo = places_client.geocode(request.destination)
    if geo:
        lat, lon = float(geo["latitude"]), float(geo["longitude"])
        verified_places = places_client.search_pois(lat, lon, limit=8)
        wx = weather_client.get_daily_forecast(lat, lon, request.start_date, request.end_date)
        if wx.get("available"):
            weather_days = wx.get("days", [])

    plan = generate_trip_plan(
        request,
        llm_client,
        verified_places=verified_places,
        weather_summary=weather_days,
    )
    trip = save_generated_trip(db, current_user, plan)
    return serialize_trip(trip, db)


@router.get("", response_model=PaginatedTripsResponse, summary="List logged-in user's trips (paginated)")
def list_trips(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedTripsResponse:
    return list_user_trips(db, current_user, page=page, page_size=page_size)


@router.post("/compare", summary="Compare two owned trips side by side")
def compare_trips(
    payload: CompareTripsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    trip_a = get_owned_trip(db, payload.trip_id_a, current_user)
    trip_b = get_owned_trip(db, payload.trip_id_b, current_user)
    return compare_two_trips(trip_a, trip_b)


@router.get("/{trip_id}", response_model=TripRecordResponse, summary="Get a single owned trip")
def get_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TripRecordResponse:
    trip = get_owned_trip(db, trip_id, current_user)
    return serialize_trip(trip, db)


@router.put("/{trip_id}", response_model=TripRecordResponse, summary="Update an owned trip and save a new version")
def update_trip(
    trip_id: int,
    payload: TripUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TripRecordResponse:
    trip = update_owned_trip(db, current_user, trip_id, payload)
    return serialize_trip(trip, db)


@router.post(
    "/{trip_id}/duplicate",
    response_model=TripRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate an owned trip",
)
def duplicate_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TripRecordResponse:
    cloned = duplicate_owned_trip(db, current_user, trip_id)
    return serialize_trip(cloned, db)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an owned trip")
def delete_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    delete_owned_trip(db, current_user, trip_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{trip_id}/versions",
    response_model=list[TripVersionResponse],
    summary="List version history for an owned trip",
)
def get_trip_versions(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TripVersionResponse]:
    return list_trip_versions(db, current_user, trip_id)


# --- Phase C: AI Travel Companion ---


@router.post(
    "/{trip_id}/modify",
    response_model=ModifyTripResponse,
    summary="Modify an existing trip via natural language patch (AI Travel Companion)",
)
def modify_trip(
    trip_id: int,
    payload: ModifyTripRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm_client: LLMClient = Depends(provide_llm_client),
) -> ModifyTripResponse:
    trip = get_owned_trip(db, trip_id, current_user)
    req_obj = TripRequest.model_validate(trip.request_json)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)

    updated_itin, assistant_msg, diff, provider_used, fallback_msg = modify_itinerary_with_companion(
        req_obj, itin_obj, payload.instruction, llm_client
    )
    reality = check_itinerary(updated_itin, pace=req_obj.pace)
    budget = calculate_budget(req_obj, updated_itin)

    saved = append_trip_version(
        db,
        trip,
        itinerary_json=updated_itin.model_dump(mode="json"),
        reality_json=reality.model_dump(mode="json"),
        budget_json=budget.model_dump(mode="json"),
        change_note=f"Companion: {payload.instruction[:180]}",
        provider_used=provider_used,
        fallback_message=fallback_msg,
    )
    return ModifyTripResponse(
        trip=serialize_trip(saved, db),
        assistant_message=assistant_msg,
        diff=diff,
        provider_used=provider_used,
        fallback_message=fallback_msg,
    )


# --- Phase D: Weather, Adaptation, and Route Optimization ---


@router.get("/{trip_id}/weather", summary="Fetch Open-Meteo current weather and forecast for a trip")
def get_trip_weather(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    weather_client: WeatherClient = Depends(provide_weather_client),
) -> dict[str, Any]:
    trip = get_owned_trip(db, trip_id, current_user)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)
    lat, lon = _trip_anchor_coords(itin_obj)
    return weather_client.get_daily_forecast(
        lat, lon, date.fromisoformat(trip.start_date), date.fromisoformat(trip.end_date)
    )


@router.get(
    "/{trip_id}/route",
    summary="Fetch real OSRM road route geometry, distance, and duration for a day",
)
def get_trip_day_route(
    trip_id: int,
    day_number: int = Query(default=1, ge=1, le=14),
    profile: str = Query(default="driving", pattern="^(driving|walking|cycling)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    routing_client: RoutingClient = Depends(provide_routing_client),
) -> dict[str, Any]:
    trip = get_owned_trip(db, trip_id, current_user)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)
    day = next((d for d in itin_obj.days if d.day_number == day_number), None)
    if not day:
        return {
            "status": "unavailable",
            "available": False,
            "provider": "osrm",
            "day_number": day_number,
            "distance_type": "unavailable",
            "distance_km": None,
            "duration_minutes": None,
            "geometry": None,
            "legs": [],
            "message": f"Day {day_number} does not exist in this trip.",
            "attribution": "Road routing © OSRM / OpenStreetMap contributors",
        }
    stops = [(act.latitude, act.longitude) for act in day.activities]
    route = routing_client.get_road_route(stops, profile=profile)
    return {"day_number": day_number, "stop_count": len(stops), **route}


@router.post(
    "/{trip_id}/adapt",
    response_model=AdaptTripResponse,
    summary="Adapt outdoor activities on rainy or extreme-heat days",
)
def adapt_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    weather_client: WeatherClient = Depends(provide_weather_client),
) -> AdaptTripResponse:
    trip = get_owned_trip(db, trip_id, current_user)
    req_obj = TripRequest.model_validate(trip.request_json)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)
    lat, lon = _trip_anchor_coords(itin_obj)

    adapted_itin, forecast, adaptations = adapt_itinerary_for_weather(
        itin_obj,
        weather_client,
        latitude=lat,
        longitude=lon,
        start_date=req_obj.start_date,
        end_date=req_obj.end_date,
    )

    if adaptations:
        reality = check_itinerary(adapted_itin, pace=req_obj.pace)
        budget = calculate_budget(req_obj, adapted_itin)
        trip = append_trip_version(
            db,
            trip,
            itinerary_json=adapted_itin.model_dump(mode="json"),
            reality_json=reality.model_dump(mode="json"),
            budget_json=budget.model_dump(mode="json"),
            change_note=f"Weather adaptation ({len(adaptations)} outdoor swap(s))",
        )
        message = f"Adapted {len(adaptations)} outdoor activity(ies) to indoor alternatives."
    elif not forecast.get("available"):
        message = str(forecast.get("message") or "Live weather forecast unavailable.")
    else:
        message = "Weather looks favorable! No outdoor swaps needed."

    return AdaptTripResponse(
        trip=serialize_trip(trip, db),
        weather_available=bool(forecast.get("available")),
        message=message,
        adaptations=adaptations,
        forecast=forecast.get("days", []),
    )


@router.post(
    "/{trip_id}/optimize-route",
    response_model=OptimizeRouteResponse,
    summary="Compute (and optionally apply) optimal activity ordering per day",
)
def optimize_trip_route(
    trip_id: int,
    payload: OptimizeRouteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> OptimizeRouteResponse:
    trip = get_owned_trip(db, trip_id, current_user)
    req_obj = TripRequest.model_validate(trip.request_json)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)

    total_saved_km = 0.0
    total_saved_min = 0
    day_suggestions: list[ReorderSuggestion] = []

    for day in itin_obj.days:
        if payload.day_number is not None and day.day_number != payload.day_number:
            continue
        if len(day.activities) < 3:
            continue
        orig_dist = route_distance_km(day.activities)
        orig_min = route_travel_minutes(day.activities)
        optimized = optimize_route_order(day.activities)
        opt_dist = route_distance_km(optimized)
        opt_min = route_travel_minutes(optimized)
        saved_km = max(0.0, round(orig_dist - opt_dist, 2))
        saved_min = max(0, orig_min - opt_min)

        day_suggestions.append(
            ReorderSuggestion(
                day_number=day.day_number,
                current_order_ids=[a.id for a in day.activities],
                suggested_order_ids=[a.id for a in optimized],
                distance_saved_km=saved_km,
                time_saved_minutes=saved_min,
            )
        )
        total_saved_km += saved_km
        total_saved_min += saved_min
        if payload.apply and saved_km > 0:
            day.activities = reschedule_day_times(optimized)

    saved_trip_resp: TripRecordResponse | None = None
    if payload.apply and total_saved_km > 0:
        reality = check_itinerary(itin_obj, pace=req_obj.pace)
        budget = calculate_budget(req_obj, itin_obj)
        saved = append_trip_version(
            db,
            trip,
            itinerary_json=itin_obj.model_dump(mode="json"),
            reality_json=reality.model_dump(mode="json"),
            budget_json=budget.model_dump(mode="json"),
            change_note=f"Route optimized (saved ~{total_saved_km:.1f} km)",
        )
        saved_trip_resp = serialize_trip(saved, db)

    return OptimizeRouteResponse(
        total_distance_saved_km=round(total_saved_km, 2),
        total_time_saved_minutes=total_saved_min,
        days=day_suggestions,
        applied=payload.apply and total_saved_km > 0,
        trip=saved_trip_resp,
    )


# --- Phase H: Share Link, Packing Checklist, Live Budget Slider ---


@router.post("/{trip_id}/share", summary="Create or return a public read-only share token")
def create_share_link(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    trip = enable_share_token(db, current_user, trip_id)
    return {"share_token": str(trip.share_token), "share_path": f"/shared/{trip.share_token}"}


@router.get(
    "/{trip_id}/checklist",
    response_model=list[ChecklistItem],
    summary="Generate weather- and activity-aware packing checklist",
)
def get_trip_checklist(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    weather_client: WeatherClient = Depends(provide_weather_client),
) -> list[ChecklistItem]:
    trip = get_owned_trip(db, trip_id, current_user)
    req_obj = TripRequest.model_validate(trip.request_json)
    itin_obj = Itinerary.model_validate(trip.itinerary_json)
    lat, lon = _trip_anchor_coords(itin_obj)
    wx = weather_client.get_daily_forecast(lat, lon, req_obj.start_date, req_obj.end_date)
    return generate_packing_checklist(req_obj, itin_obj, wx.get("days", []))


@router.post(
    "/{trip_id}/reoptimize-budget",
    response_model=BudgetReport,
    summary="Recalculate budget estimate and suggestions for a new target INR budget",
)
def reoptimize_budget(
    trip_id: int,
    payload: BudgetReoptimizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetReport:
    trip = get_owned_trip(db, trip_id, current_user)
    req_obj = TripRequest.model_validate(trip.request_json).model_copy(
        update={"budget_inr": payload.budget_inr}
    )
    # Automatically suggest tier matching the slider budget per traveler/day
    per_person_day = payload.budget_inr / max(1, req_obj.travelers * req_obj.num_days)
    if per_person_day < 3000:
        req_obj = req_obj.model_copy(update={"budget_tier": "budget"})
    elif per_person_day < 7000:
        req_obj = req_obj.model_copy(update={"budget_tier": "mid"})
    else:
        req_obj = req_obj.model_copy(update={"budget_tier": "luxury"})

    itin_obj = Itinerary.model_validate(trip.itinerary_json)
    report = calculate_budget(req_obj, itin_obj)
    if payload.apply:
        reality = check_itinerary(itin_obj, pace=req_obj.pace)
        append_trip_version(
            db,
            trip,
            itinerary_json=itin_obj.model_dump(mode="json"),
            reality_json=reality.model_dump(mode="json"),
            budget_json=report.model_dump(mode="json"),
            request_json=req_obj.model_dump(mode="json"),
            budget_inr=req_obj.budget_inr,
            change_note=f"Budget adjusted to INR {payload.budget_inr:,.0f} ({req_obj.budget_tier})",
        )
    return report
