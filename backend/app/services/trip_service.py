"""Trip CRUD, versioning, ownership checks, and serialization service."""

from __future__ import annotations

import secrets
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Trip, TripVersion, User
from app.schemas import (
    Itinerary,
    PaginatedTripsResponse,
    TripPlan,
    TripRecordResponse,
    TripRequest,
    TripSummaryResponse,
    TripUpdateRequest,
    TripVersionResponse,
)
from app.services.budget import calculate_budget
from app.services.reality_checker import check_itinerary


def serialize_trip(trip: Trip, db: Session | None = None) -> TripRecordResponse:
    version_count = len(trip.versions) if trip.versions is not None else 1
    if db is not None:
        count_val = db.scalar(select(func.count(TripVersion.id)).where(TripVersion.trip_id == trip.id))
        version_count = int(count_val or 0)
    return TripRecordResponse(
        id=trip.id,
        title=trip.title,
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
        budget_inr=trip.budget_inr,
        travelers=trip.travelers,
        request_json=trip.request_json,
        itinerary_json=trip.itinerary_json,
        reality_report_json=trip.reality_report_json,
        budget_report_json=trip.budget_report_json,
        provider_used=trip.provider_used,
        fallback_message=trip.fallback_message,
        share_token=trip.share_token,
        version_count=version_count,
        created_at=trip.created_at,
        updated_at=trip.updated_at,
    )


def get_owned_trip(db: Session, trip_id: int, user: User) -> Trip:
    trip = db.get(Trip, trip_id)
    if not trip:
        raise AppError(404, "TRIP_NOT_FOUND", f"Trip #{trip_id} was not found.")
    if trip.user_id != user.id:
        raise AppError(403, "FORBIDDEN", "You do not have permission to access this trip.")
    return trip


def save_generated_trip(
    db: Session,
    user: User,
    plan: TripPlan,
    *,
    change_note: str = "Initial AI-generated itinerary",
) -> Trip:
    trip = Trip(
        user_id=user.id,
        title=plan.itinerary.title,
        destination=plan.request.destination,
        start_date=plan.request.start_date.isoformat(),
        end_date=plan.request.end_date.isoformat(),
        travelers=plan.request.travelers,
        budget_inr=plan.request.budget_inr,
        request_json=plan.request.model_dump(mode="json"),
        itinerary_json=plan.itinerary.model_dump(mode="json"),
        reality_report_json=plan.reality_report.model_dump(mode="json"),
        budget_report_json=plan.budget_report.model_dump(mode="json"),
        provider_used=plan.provider_used,
        fallback_message=plan.fallback_message,
    )
    db.add(trip)
    db.flush()

    version = TripVersion(
        trip_id=trip.id,
        version_number=1,
        change_note=change_note,
        itinerary_json=trip.itinerary_json,
        reality_report_json=trip.reality_report_json,
        budget_report_json=trip.budget_report_json,
    )
    db.add(version)
    db.commit()
    db.refresh(trip)
    return trip


def append_trip_version(
    db: Session,
    trip: Trip,
    *,
    itinerary_json: dict[str, Any],
    reality_json: dict[str, Any],
    budget_json: dict[str, Any],
    change_note: str,
    title: str | None = None,
    request_json: dict[str, Any] | None = None,
    budget_inr: float | None = None,
    provider_used: str | None = None,
    fallback_message: str | None = None,
) -> Trip:
    max_v = db.scalar(
        select(func.max(TripVersion.version_number)).where(TripVersion.trip_id == trip.id)
    )
    next_version = int(max_v or 0) + 1

    trip.itinerary_json = itinerary_json
    trip.reality_report_json = reality_json
    trip.budget_report_json = budget_json
    if title:
        trip.title = title
    if request_json is not None:
        trip.request_json = request_json
    if budget_inr is not None:
        trip.budget_inr = budget_inr
    if provider_used is not None:
        trip.provider_used = provider_used
    if fallback_message is not None:
        trip.fallback_message = fallback_message

    db.add(
        TripVersion(
            trip_id=trip.id,
            version_number=next_version,
            change_note=change_note[:250],
            itinerary_json=itinerary_json,
            reality_report_json=reality_json,
            budget_report_json=budget_json,
        )
    )
    db.commit()
    db.refresh(trip)
    return trip


def list_user_trips(
    db: Session, user: User, *, page: int = 1, page_size: int = 10
) -> PaginatedTripsResponse:
    total = int(
        db.scalar(select(func.count(Trip.id)).where(Trip.user_id == user.id)) or 0
    )
    rows = db.scalars(
        select(Trip)
        .where(Trip.user_id == user.id)
        .order_by(Trip.updated_at.desc(), Trip.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        TripSummaryResponse(
            id=t.id,
            title=t.title,
            destination=t.destination,
            start_date=t.start_date,
            end_date=t.end_date,
            budget_inr=t.budget_inr,
            travelers=t.travelers,
            score=int(t.reality_report_json.get("score", 0)),
            verdict=str(t.reality_report_json.get("verdict", "realistic")),
            total_estimated_inr=float(t.budget_report_json.get("total_estimated_inr", 0.0)),
            provider_used=t.provider_used,
            share_token=t.share_token,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in rows
    ]
    return PaginatedTripsResponse(items=items, total=total, page=page, page_size=page_size)


def update_owned_trip(
    db: Session, user: User, trip_id: int, payload: TripUpdateRequest
) -> Trip:
    trip = get_owned_trip(db, trip_id, user)
    req_obj = payload.request or TripRequest.model_validate(trip.request_json)
    itin_obj = payload.itinerary or Itinerary.model_validate(trip.itinerary_json)

    reality = check_itinerary(itin_obj, pace=req_obj.pace)
    budget = calculate_budget(req_obj, itin_obj)
    return append_trip_version(
        db,
        trip,
        itinerary_json=itin_obj.model_dump(mode="json"),
        reality_json=reality.model_dump(mode="json"),
        budget_json=budget.model_dump(mode="json"),
        change_note=payload.change_note,
        title=payload.title or itin_obj.title,
        request_json=req_obj.model_dump(mode="json"),
        budget_inr=req_obj.budget_inr,
    )


def duplicate_owned_trip(db: Session, user: User, trip_id: int) -> Trip:
    orig = get_owned_trip(db, trip_id, user)
    copy_title = f"{orig.title} (Copy)"[:160]
    new_itin = dict(orig.itinerary_json)
    new_itin["title"] = copy_title

    cloned = Trip(
        user_id=user.id,
        title=copy_title,
        destination=orig.destination,
        start_date=orig.start_date,
        end_date=orig.end_date,
        travelers=orig.travelers,
        budget_inr=orig.budget_inr,
        request_json=dict(orig.request_json),
        itinerary_json=new_itin,
        reality_report_json=dict(orig.reality_report_json),
        budget_report_json=dict(orig.budget_report_json),
        provider_used=orig.provider_used,
        fallback_message=orig.fallback_message,
    )
    db.add(cloned)
    db.flush()
    db.add(
        TripVersion(
            trip_id=cloned.id,
            version_number=1,
            change_note=f"Duplicated from Trip #{orig.id}",
            itinerary_json=cloned.itinerary_json,
            reality_report_json=cloned.reality_report_json,
            budget_report_json=cloned.budget_report_json,
        )
    )
    db.commit()
    db.refresh(cloned)
    return cloned


def delete_owned_trip(db: Session, user: User, trip_id: int) -> None:
    trip = get_owned_trip(db, trip_id, user)
    db.delete(trip)
    db.commit()


def list_trip_versions(db: Session, user: User, trip_id: int) -> list[TripVersionResponse]:
    trip = get_owned_trip(db, trip_id, user)
    rows = db.scalars(
        select(TripVersion)
        .where(TripVersion.trip_id == trip.id)
        .order_by(TripVersion.version_number.desc())
    ).all()
    return [TripVersionResponse.model_validate(r) for r in rows]


def enable_share_token(db: Session, user: User, trip_id: int) -> Trip:
    trip = get_owned_trip(db, trip_id, user)
    if not trip.share_token:
        trip.share_token = secrets.token_urlsafe(18)
        db.commit()
        db.refresh(trip)
    return trip


def get_trip_by_share_token(db: Session, share_token: str) -> Trip:
    trip = db.scalar(select(Trip).where(Trip.share_token == share_token))
    if not trip:
        raise AppError(404, "SHARED_TRIP_NOT_FOUND", "This shared trip link is invalid or expired.")
    return trip
