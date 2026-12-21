"""SQLAlchemy 2.x ORM models for users, trips, and trip version history."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    trips: Mapped[list[Trip]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    destination: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    start_date: Mapped[str] = mapped_column(String(20), nullable=False)
    end_date: Mapped[str] = mapped_column(String(20), nullable=False)
    travelers: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    budget_inr: Mapped[float] = mapped_column(Float, nullable=False)

    # JSON columns keep schema portable between SQLite and PostgreSQL
    request_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    itinerary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    reality_report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    budget_report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)

    provider_used: Mapped[str] = mapped_column(String(40), default="mock", nullable=False)
    fallback_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    share_token: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    owner: Mapped[User] = relationship(back_populates="trips")
    versions: Mapped[list[TripVersion]] = relationship(
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="TripVersion.version_number.desc()",
    )


class TripVersion(Base):
    __tablename__ = "trip_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_note: Mapped[str] = mapped_column(String(255), default="Initial version", nullable=False)
    itinerary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    reality_report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    budget_report_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    trip: Mapped[Trip] = relationship(back_populates="versions")
