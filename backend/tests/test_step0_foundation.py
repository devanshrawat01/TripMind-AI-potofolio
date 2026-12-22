"""Step 0 foundation tests: geo, reality checker, budget, mock planner, endpoints."""

from datetime import date

from fastapi.testclient import TestClient

from app.ai.mock import MockLLMClient
from app.main import app
from app.schemas import Activity, DayPlan, Itinerary, TripRequest
from app.services.budget import calculate_budget
from app.services.geo import (
    estimate_travel_minutes,
    haversine_km,
    optimize_route_order,
    route_distance_km,
)
from app.services.reality_checker import check_itinerary

client = TestClient(app)


def _sample_request(**overrides) -> TripRequest:
    data = {
        "origin": "Delhi",
        "destination": "Jaipur",
        "start_date": date(2027, 2, 10),
        "end_date": date(2027, 2, 12),
        "travelers": 2,
        "budget_inr": 35000,
        "budget_tier": "mid",
        "pace": "balanced",
        "interests": ["heritage", "food"],
    }
    data.update(overrides)
    return TripRequest(**data)


def test_haversine_and_travel_time():
    # Delhi to Agra ~ 180 km straight line
    dist = haversine_km(28.6139, 77.2090, 27.1767, 78.0081)
    assert 170 < dist < 210
    same_spot_min = estimate_travel_minutes(26.91, 75.78, 26.91, 75.78)
    assert same_spot_min == 5


def test_route_optimization_reduces_backtracking():
    a = Activity(
        id="a1", name="Start", start_time="09:00", end_time="10:00",
        duration_minutes=60, latitude=26.90, longitude=75.78,
    )
    far = Activity(
        id="a2", name="Far East", start_time="10:30", end_time="11:30",
        duration_minutes=60, latitude=26.90, longitude=75.95,
    )
    near = Activity(
        id="a3", name="Near Start", start_time="12:00", end_time="13:00",
        duration_minutes=60, latitude=26.90, longitude=75.80,
    )
    bad_order = [a, far, near]
    optimized = optimize_route_order(bad_order)
    assert optimized[0].id == "a1"
    assert route_distance_km(optimized) < route_distance_km(bad_order)


def test_reality_checker_flags_issues():
    itinerary = Itinerary(
        title="Overpacked Day",
        destination="Jaipur",
        days=[
            DayPlan(
                day_number=1,
                date=date(2027, 2, 10),
                activities=[
                    Activity(
                        id="1", name="Early Stop", start_time="06:30", end_time="08:00",
                        duration_minutes=90, latitude=26.90, longitude=75.78,
                    ),
                    Activity(
                        id="2", name="Far Jump", start_time="08:05", end_time="10:00",
                        duration_minutes=115, latitude=27.05, longitude=75.98,
                    ),
                    Activity(
                        id="3", name="Backtrack Stop", start_time="12:00", end_time="14:00",
                        duration_minutes=120, latitude=26.91, longitude=75.79,
                    ),
                ],
            )
        ],
    )
    report = check_itinerary(itinerary, pace="relaxed")
    codes = {i.code for i in report.issues}
    assert "OUTSIDE_HOURS" in codes
    assert "INSUFFICIENT_TRAVEL_TIME" in codes
    assert "ROUTE_BACKTRACKING" in codes
    assert report.score < 80
    assert report.verdict in ("tight", "unrealistic")
    assert len(report.reorder_suggestions) == 1


def test_budget_estimator_over_and_under():
    req_low = _sample_request(budget_inr=5000, budget_tier="luxury")
    raw = MockLLMClient().generate_itinerary_json(req_low)
    itinerary = Itinerary.model_validate_json(raw)
    report = calculate_budget(req_low, itinerary)
    assert report.currency == "INR"
    assert report.is_estimate is True
    assert report.within_budget is False
    assert len(report.suggestions) >= 2
    assert any(s.estimated_savings_inr > 0 for s in report.suggestions)

    req_high = _sample_request(budget_inr=200000, budget_tier="budget")
    report_ok = calculate_budget(req_high, itinerary)
    assert report_ok.within_budget is True


def test_step0_endpoints():
    from app.deps import provide_llm_client

    app.dependency_overrides[provide_llm_client] = lambda: MockLLMClient()
    try:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        req = _sample_request().model_dump(mode="json")
        gen = client.post("/api/trips/generate", json=req)
        assert gen.status_code == 200
        body = gen.json()
        assert body["provider_used"] == "mock"
        assert "[MOCK]" in body["itinerary"]["days"][0]["activities"][0]["name"]
        assert body["reality_report"]["score"] >= 80
        assert body["budget_report"]["is_estimate"] is True

        chk = client.post(
            "/api/trips/check",
            json={"itinerary": body["itinerary"], "pace": "balanced"},
        )
        assert chk.status_code == 200
        assert chk.json()["verdict"] == "realistic"

        bdg = client.post(
            "/api/trips/budget",
            json={"request": req, "itinerary": body["itinerary"]},
        )
        assert bdg.status_code == 200
        assert bdg.json()["currency"] == "INR"
    finally:
        app.dependency_overrides.pop(provide_llm_client, None)
