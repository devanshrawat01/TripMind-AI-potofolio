"""Idempotent demo seed script for instant recruiter demos.

Run from backend/:
    .venv\\Scripts\\python.exe -m scripts.seed_demo
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select

from app.ai.mock import MockLLMClient
from app.database import SessionLocal, init_db
from app.models import Trip, User
from app.schemas import TripRequest
from app.security import hash_password
from app.services.planner import generate_trip_plan
from app.services.trip_service import save_generated_trip

DEMO_EMAIL = "demo@tripmind.ai"
DEMO_PASSWORD = "DemoPass123!"


def seed_demo_data() -> dict[str, str]:
    init_db()
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if not user:
            user = User(
                email=DEMO_EMAIL,
                full_name="Recruiter Demo",
                hashed_password=hash_password(DEMO_PASSWORD),
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        existing_trips = db.scalars(select(Trip).where(Trip.user_id == user.id)).all()
        if existing_trips:
            return {"status": "already_seeded", "email": DEMO_EMAIL, "trips": str(len(existing_trips))}

        llm = MockLLMClient()
        start = date.today() + timedelta(days=5)

        demo_requests = [
            TripRequest(
                origin="Delhi",
                destination="Jaipur",
                start_date=start,
                end_date=start + timedelta(days=2),
                travelers=2,
                budget_inr=36000,
                budget_tier="mid",
                pace="balanced",
                interests=["heritage", "food", "culture"],
            ),
            TripRequest(
                origin="Mumbai",
                destination="Goa",
                start_date=start + timedelta(days=10),
                end_date=start + timedelta(days=13),
                travelers=3,
                budget_inr=42000,
                budget_tier="budget",
                pace="relaxed",
                interests=["beaches", "food", "nature"],
            ),
        ]

        for req in demo_requests:
            plan = generate_trip_plan(req, llm)
            save_generated_trip(db, user, plan, change_note="Seeded demo trip")

        return {"status": "seeded", "email": DEMO_EMAIL, "trips": str(len(demo_requests))}
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_demo_data())
