"""Public read-only endpoints (shareable trip links)."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.trip_service import get_trip_by_share_token

router = APIRouter(prefix="/api/public", tags=["public"])


@router.get("/trips/{share_token}", summary="View a publicly shared read-only trip")
def get_shared_trip(share_token: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    trip = get_trip_by_share_token(db, share_token)
    return {
        "title": trip.title,
        "destination": trip.destination,
        "start_date": trip.start_date,
        "end_date": trip.end_date,
        "travelers": trip.travelers,
        "budget_inr": trip.budget_inr,
        "provider_used": trip.provider_used,
        "itinerary_json": trip.itinerary_json,
        "reality_report_json": trip.reality_report_json,
        "budget_report_json": trip.budget_report_json,
        "disclaimer": "Read-only shared trip. All prices are estimates.",
    }
