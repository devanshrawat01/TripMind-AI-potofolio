"""Pydantic schemas shared across routes, services, and AI layers."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

BudgetTier = Literal["budget", "mid", "luxury"]
TravelPace = Literal["relaxed", "balanced", "packed"]
DataSource = Literal["verified", "ai_suggested"]
IssueSeverity = Literal["info", "warning", "error"]
Verdict = Literal["realistic", "tight", "unrealistic"]
ActivityCategory = Literal[
    "sightseeing",
    "food",
    "nature",
    "culture",
    "shopping",
    "adventure",
    "nightlife",
    "relaxation",
    "transit",
]


class TripRequest(BaseModel):
    """Input specification for generating a trip itinerary."""

    origin: str = Field(default="Delhi", min_length=2, max_length=100)
    destination: str = Field(..., min_length=2, max_length=100)
    start_date: date
    end_date: date
    travelers: int = Field(default=2, ge=1, le=20)
    budget_inr: float = Field(..., gt=0, le=10_000_000)
    budget_tier: BudgetTier = "mid"
    pace: TravelPace = "balanced"
    interests: list[str] = Field(default_factory=lambda: ["sightseeing", "food"])
    accommodation_preference: str | None = Field(default=None, max_length=120)
    transport_preference: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("origin", "destination")
    @classmethod
    def strip_city(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("City name must be at least 2 characters.")
        return cleaned

    @field_validator("interests")
    @classmethod
    def normalize_interests(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip().lower() for v in values if v and v.strip()]
        return cleaned[:10] if cleaned else ["sightseeing", "food"]

    @model_validator(mode="after")
    def validate_dates(self) -> TripRequest:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        if (self.end_date - self.start_date).days + 1 > 14:
            raise ValueError("Trips cannot exceed 14 days in this version.")
        return self

    @property
    def num_days(self) -> int:
        return (self.end_date - self.start_date).days + 1


class Activity(BaseModel):
    """A single scheduled stop in a day's itinerary."""

    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=2, max_length=160)
    category: ActivityCategory = "sightseeing"
    description: str = Field(default="", max_length=500)
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    duration_minutes: int = Field(..., ge=15, le=720)
    estimated_cost_inr: float = Field(default=0.0, ge=0, le=500_000)
    cost_label: str = "estimate"
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    is_outdoor: bool = True
    source: DataSource = "ai_suggested"
    suggested_location: str | None = Field(default=None, max_length=200)
    tips: str | None = Field(default=None, max_length=300)

    @field_validator("start_time", "end_time")
    @classmethod
    def check_hhmm(cls, value: str) -> str:
        hour, minute = int(value[:2]), int(value[3:])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Time must be a valid HH:MM value.")
        return value

    @model_validator(mode="after")
    def check_time_order(self) -> Activity:
        s_min = int(self.start_time[:2]) * 60 + int(self.start_time[3:])
        e_min = int(self.end_time[:2]) * 60 + int(self.end_time[3:])
        if e_min <= s_min:
            raise ValueError(f"end_time ({self.end_time}) must be after start_time ({self.start_time}).")
        return self


class DayPlan(BaseModel):
    """One calendar day of activities."""

    day_number: int = Field(..., ge=1, le=14)
    date: date
    theme: str = Field(default="Exploring", max_length=120)
    activities: list[Activity] = Field(default_factory=list)
    weather_note: str | None = None
    meal_suggestion: str | None = Field(default=None, max_length=250)
    accommodation_suggestion: str | None = Field(default=None, max_length=250)
    travel_suggestion: str | None = Field(default=None, max_length=250)
    travel_notes: str | None = Field(default=None, max_length=300)


class Itinerary(BaseModel):
    """Full day-by-day schedule for a trip."""

    title: str = Field(..., min_length=2, max_length=160)
    destination: str = Field(..., min_length=2, max_length=100)
    summary: str = Field(default="", max_length=600)
    days: list[DayPlan] = Field(..., min_length=1)
    generated_by: str = "mock"
    notice: str | None = None


class Issue(BaseModel):
    """A single finding from the Travel Reality Checker."""

    code: str
    severity: IssueSeverity
    day_number: int | None = None
    activity_ids: list[str] = Field(default_factory=list)
    message: str
    suggestion: str | None = None


class ReorderSuggestion(BaseModel):
    """Suggested activity order for a day to reduce travel distance."""

    day_number: int
    current_order_ids: list[str]
    suggested_order_ids: list[str]
    distance_saved_km: float
    time_saved_minutes: int


class RealityReport(BaseModel):
    """Deterministic feasibility analysis of an itinerary."""

    score: int = Field(..., ge=0, le=100)
    verdict: Verdict
    total_distance_km: float = Field(..., ge=0)
    total_travel_minutes: int = Field(..., ge=0)
    issues: list[Issue] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    reorder_suggestions: list[ReorderSuggestion] = Field(default_factory=list)
    repair_attempted: bool = False


class BudgetBreakdown(BaseModel):
    """Estimated cost breakdown in INR."""

    accommodation_inr: float
    food_inr: float
    intercity_transport_inr: float
    local_transport_inr: float
    activities_inr: float
    buffer_inr: float


class BudgetSuggestion(BaseModel):
    """Actionable saving suggestion when over or near budget."""

    title: str
    description: str
    estimated_savings_inr: float
    category: str


class BudgetReport(BaseModel):
    """Deterministic INR budget estimate and optimization report."""

    currency: str = "INR"
    is_estimate: bool = True
    disclaimer: str = "All prices are estimates based on heuristic INR averages, not live quotes."
    target_budget_inr: float
    total_estimated_inr: float
    per_person_inr: float
    difference_inr: float
    within_budget: bool
    breakdown: BudgetBreakdown
    suggestions: list[BudgetSuggestion] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


class TripPlan(BaseModel):
    """Combined output of generate -> validate -> reality check -> budget."""

    request: TripRequest
    itinerary: Itinerary
    reality_report: RealityReport
    budget_report: BudgetReport
    provider_used: str = "mock"
    generation_status: Literal["ai", "mock", "fallback"] = "mock"
    fallback_message: str | None = None
    weather_summary: list[dict[str, Any]] = Field(default_factory=list)


class CheckRequest(BaseModel):
    """Payload for POST /api/trips/check."""

    itinerary: Itinerary
    pace: TravelPace = "balanced"


class BudgetCalcRequest(BaseModel):
    """Payload for POST /api/trips/budget."""

    request: TripRequest
    itinerary: Itinerary


class HealthResponse(BaseModel):
    """Response for GET /api/health."""

    status: str = "ok"
    app: str = "TripMind AI"
    version: str = "1.0.0"
    llm_provider: str = "mock"
    database: str = "connected"


# --- Auth & Trip CRUD Schemas (used in Phases B+) ---


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TripRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    destination: str
    start_date: str
    end_date: str
    budget_inr: float
    travelers: int
    request_json: dict[str, Any]
    itinerary_json: dict[str, Any]
    reality_report_json: dict[str, Any]
    budget_report_json: dict[str, Any]
    provider_used: str
    fallback_message: str | None = None
    share_token: str | None = None
    version_count: int = 1
    created_at: datetime
    updated_at: datetime


class TripSummaryResponse(BaseModel):
    id: int
    title: str
    destination: str
    start_date: str
    end_date: str
    budget_inr: float
    travelers: int
    score: int
    verdict: str
    total_estimated_inr: float
    provider_used: str
    share_token: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedTripsResponse(BaseModel):
    items: list[TripSummaryResponse]
    total: int
    page: int
    page_size: int


class TripUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    itinerary: Itinerary | None = None
    request: TripRequest | None = None
    change_note: str = Field(default="Manual update", max_length=200)


class TripVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    version_number: int
    change_note: str
    created_at: datetime


# --- AI Travel Companion Patch Schemas (Phase C) ---


class PatchOperation(BaseModel):
    """One atomic edit applied deterministically to an itinerary."""

    op: Literal["add", "remove", "move", "replace"]
    day_number: int = Field(..., ge=1, le=14)
    target_day_number: int | None = Field(default=None, ge=1, le=14)
    activity_id: str | None = None
    activity: Activity | None = None
    reason: str = Field(default="", max_length=300)


class CompanionPatchPlan(BaseModel):
    """Structured output expected from the AI Travel Companion."""

    assistant_message: str = Field(..., min_length=1, max_length=600)
    operations: list[PatchOperation] = Field(default_factory=list)


class ModifyTripRequest(BaseModel):
    instruction: str = Field(..., min_length=3, max_length=500)


class DiffItem(BaseModel):
    op: str
    day_number: int
    summary: str
    activity_name: str | None = None


class ModifyTripResponse(BaseModel):
    trip: TripRecordResponse
    assistant_message: str
    diff: list[DiffItem]
    provider_used: str
    fallback_message: str | None = None


# --- Weather, Adaptation, Discovery, Extras Schemas (Phases D & H) ---


class AdaptTripResponse(BaseModel):
    trip: TripRecordResponse
    weather_available: bool
    message: str
    adaptations: list[dict[str, Any]]
    forecast: list[dict[str, Any]]


class OptimizeRouteRequest(BaseModel):
    day_number: int | None = Field(default=None, ge=1, le=14)
    apply: bool = False


class OptimizeRouteResponse(BaseModel):
    total_distance_saved_km: float
    total_time_saved_minutes: int
    days: list[ReorderSuggestion]
    applied: bool
    trip: TripRecordResponse | None = None


class CompareTripsRequest(BaseModel):
    trip_id_a: int
    trip_id_b: int


class ChecklistItem(BaseModel):
    id: str
    category: str
    label: str
    reason: str
    packed: bool = False


class BudgetReoptimizeRequest(BaseModel):
    budget_inr: float = Field(..., gt=0, le=10_000_000)
    apply: bool = False
