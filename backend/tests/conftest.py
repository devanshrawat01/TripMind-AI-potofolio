"""Comprehensive test fixtures and fake external clients (never hits real APIs)."""

from __future__ import annotations

import os
from collections.abc import Generator
from datetime import date, timedelta
from typing import Any

# Use an isolated in-memory/file test DB and disable rate limiting in normal tests
os.environ["APP_ENV"] = "testing"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///./test_tripmind.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.ai.mock import MockLLMClient
from app.database import Base, get_db
from app.deps import provide_llm_client
from app.main import app
from app.routes.trips import provide_places_client, provide_weather_client
from app.services.places import PlacesClient
from app.services.weather import WeatherClient

TEST_ENGINE = create_engine(
    "sqlite:///./test_tripmind.db",
    connect_args={"check_same_thread": False},
    future=True,
)
TestSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False, expire_on_commit=False)


class FakePlacesClient(PlacesClient):
    """Deterministic fake OSM client for tests."""

    def __init__(self, available: bool = True) -> None:
        self.available = available

    def geocode(self, city: str) -> dict[str, Any] | None:
        if not self.available:
            return None
        return {
            "name": f"{city}, India",
            "latitude": 26.9124,
            "longitude": 75.7873,
            "source": "verified",
        }

    def reverse_geocode(self, latitude: float, longitude: float) -> dict[str, Any] | None:
        if not self.available:
            return None
        return {
            "display_name": "Jaipur, Rajasthan, India",
            "city": "Jaipur",
            "state": "Rajasthan",
            "country": "India",
            "latitude": latitude,
            "longitude": longitude,
            "source": "verified",
            "attribution": "© OpenStreetMap contributors",
        }

    def search_pois(
        self,
        latitude: float,
        longitude: float,
        *,
        radius_m: int = 4000,
        limit: int = 12,
        categories: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        if not self.available:
            return []
        return [
            {
                "name": "Hawa Mahal",
                "category": "sightseeing",
                "latitude": 26.9239,
                "longitude": 75.8267,
                "is_outdoor": True,
                "source": "verified",
                "osm_id": 1001,
            },
            {
                "name": "Albert Hall Museum",
                "category": "culture",
                "latitude": 26.8951,
                "longitude": 75.8054,
                "is_outdoor": False,
                "source": "verified",
                "osm_id": 1002,
            },
        ]


class FakeWeatherClient(WeatherClient):
    """Deterministic fake Open-Meteo client for tests."""

    def __init__(self, available: bool = True, rainy: bool = True) -> None:
        self.available = available
        self.rainy = rainy

    def get_daily_forecast(
        self, latitude: float, longitude: float, start_date: date, end_date: date
    ) -> dict[str, Any]:
        if not self.available:
            return {
                "available": False,
                "source": "open-meteo",
                "message": "Out of forecast range",
                "days": [],
            }
        days = []
        cursor = start_date
        while cursor <= end_date:
            days.append(
                {
                    "date": cursor.isoformat(),
                    "condition": "Moderate rain" if self.rainy else "Clear sky",
                    "weather_code": 63 if self.rainy else 0,
                    "temp_max_c": 29.0 if self.rainy else 26.0,
                    "temp_min_c": 11.0 if self.rainy else 16.0,
                    "rain_probability": 85 if self.rainy else 5,
                    "is_rainy": self.rainy,
                    "is_extreme_heat": False,
                    "source": "verified",
                }
            )
            cursor += timedelta(days=1)
        return {"available": True, "source": "open-meteo", "message": None, "days": days}


@pytest.fixture(autouse=True)
def reset_db() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=TEST_ENGINE)
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def api_client() -> Generator[TestClient, None, None]:
    def _override_db() -> Generator[Session, None, None]:
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[provide_llm_client] = lambda: MockLLMClient()
    app.dependency_overrides[provide_places_client] = lambda: FakePlacesClient(available=True)
    app.dependency_overrides[provide_weather_client] = lambda: FakeWeatherClient(available=True, rainy=True)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_and_get_headers(
    api_client: TestClient, email: str = "traveler@example.com", password: str = "StrongPass123!"
) -> dict[str, str]:
    resp = api_client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "full_name": "Test Traveler"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def sample_trip_payload(**overrides: Any) -> dict[str, Any]:
    start = date.today() + timedelta(days=2)
    end = start + timedelta(days=2)
    data = {
        "origin": "Delhi",
        "destination": "Jaipur",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "travelers": 2,
        "budget_inr": 35000,
        "budget_tier": "mid",
        "pace": "balanced",
        "interests": ["heritage", "food"],
    }
    data.update(overrides)
    return data
