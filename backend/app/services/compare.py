"""Side-by-side trip comparison service."""

from __future__ import annotations

from typing import Any

from app.models import Trip


def _summarize(trip: Trip) -> dict[str, Any]:
    itin = trip.itinerary_json or {}
    reality = trip.reality_report_json or {}
    budget = trip.budget_report_json or {}
    days = itin.get("days", [])
    activity_count = sum(len(d.get("activities", [])) for d in days)
    return {
        "id": trip.id,
        "title": trip.title,
        "destination": trip.destination,
        "start_date": trip.start_date,
        "end_date": trip.end_date,
        "days_count": len(days),
        "travelers": trip.travelers,
        "activity_count": activity_count,
        "score": int(reality.get("score", 0)),
        "verdict": str(reality.get("verdict", "realistic")),
        "total_distance_km": float(reality.get("total_distance_km", 0.0)),
        "total_travel_minutes": int(reality.get("total_travel_minutes", 0)),
        "issues_count": len(reality.get("issues", [])),
        "target_budget_inr": float(budget.get("target_budget_inr", trip.budget_inr)),
        "total_estimated_inr": float(budget.get("total_estimated_inr", 0.0)),
        "per_person_inr": float(budget.get("per_person_inr", 0.0)),
        "within_budget": bool(budget.get("within_budget", False)),
        "provider_used": trip.provider_used,
    }


def compare_two_trips(trip_a: Trip, trip_b: Trip) -> dict[str, Any]:
    sa = _summarize(trip_a)
    sb = _summarize(trip_b)

    def _pick(val_a: float, val_b: float, higher_is_better: bool) -> str:
        if abs(val_a - val_b) < 1e-6:
            return "tie"
        if higher_is_better:
            return "a" if val_a > val_b else "b"
        return "a" if val_a < val_b else "b"

    return {
        "trip_a": sa,
        "trip_b": sb,
        "winners": {
            "score": _pick(sa["score"], sb["score"], higher_is_better=True),
            "cost": _pick(sa["total_estimated_inr"], sb["total_estimated_inr"], higher_is_better=False),
            "travel_time": _pick(sa["total_travel_minutes"], sb["total_travel_minutes"], higher_is_better=False),
            "distance": _pick(sa["total_distance_km"], sb["total_distance_km"], higher_is_better=False),
        },
        "disclaimer": "All costs compared are INR estimates, not live quotes.",
    }
