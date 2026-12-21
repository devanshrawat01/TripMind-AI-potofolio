"""Minimal Step 0 FastAPI app (expanded in Phases A-D)."""

from fastapi import FastAPI

from app.ai.mock import MockLLMClient
from app.schemas import (
    BudgetCalcRequest,
    BudgetReport,
    CheckRequest,
    HealthResponse,
    RealityReport,
    TripPlan,
    TripRequest,
)
from app.services.budget import calculate_budget
from app.services.planner import generate_trip_plan
from app.services.reality_checker import check_itinerary

app = FastAPI(title="TripMind AI API", version="0.1.0")


@app.get("/api/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", app="TripMind AI", version="0.1.0", llm_provider="mock")


@app.post("/api/trips/generate", response_model=TripPlan, tags=["trips"])
def generate_trip(request: TripRequest) -> TripPlan:
    return generate_trip_plan(request, MockLLMClient())


@app.post("/api/trips/check", response_model=RealityReport, tags=["trips"])
def check_trip(payload: CheckRequest) -> RealityReport:
    return check_itinerary(payload.itinerary, pace=payload.pace)


@app.post("/api/trips/budget", response_model=BudgetReport, tags=["trips"])
def budget_trip(payload: BudgetCalcRequest) -> BudgetReport:
    return calculate_budget(payload.request, payload.itinerary)
