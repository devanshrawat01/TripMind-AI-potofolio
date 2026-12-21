"""Tests for Gemini/Ollama clients, retry/backoff, validation retry, and repair loop."""

from __future__ import annotations

import json
from datetime import date

import httpx
import pytest

from app.ai.base import LLMClient, LLMQuotaError
from app.ai.gemini import GeminiLLMClient
from app.ai.mock import MockLLMClient
from app.ai.ollama import OllamaLLMClient
from app.schemas import Issue, Itinerary, TripRequest
from app.services.planner import generate_trip_plan


def _req() -> TripRequest:
    return TripRequest(
        origin="Delhi",
        destination="Jaipur",
        start_date=date(2027, 3, 1),
        end_date=date(2027, 3, 2),
        travelers=2,
        budget_inr=30000,
        budget_tier="mid",
        pace="balanced",
    )


def test_gemini_client_parses_response_and_retries_429():
    valid_json = MockLLMClient().generate_itinerary_json(_req())
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(429, json={"error": "quota"})
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": valid_json}]}}]},
        )

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as fake_http:
        client = GeminiLLMClient(
            api_key="test-key",
            max_retries=2,
            backoff_base_seconds=0.0,
            http_client=fake_http,
        )
        out = client.generate_itinerary_json(_req())
    assert attempts["count"] == 2
    assert json.loads(out)["destination"] == "Jaipur"


def test_gemini_quota_exhaustion_triggers_planner_fallback():
    def always_429(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": "quota exceeded"})

    with httpx.Client(transport=httpx.MockTransport(always_429)) as fake_http:
        gem = GeminiLLMClient(
            api_key="test-key",
            max_retries=1,
            backoff_base_seconds=0.0,
            http_client=fake_http,
        )
        plan = generate_trip_plan(_req(), gem)
    assert plan.provider_used == "mock"
    assert plan.fallback_message is not None
    assert "429" in plan.fallback_message


def test_gemini_raises_quota_error_directly():
    def always_429(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(always_429)) as fake_http:
        gem = GeminiLLMClient(api_key="k", max_retries=0, http_client=fake_http)
        with pytest.raises(LLMQuotaError):
            gem.generate_itinerary_json(_req())


def test_ollama_client_fake_transport():
    valid_json = MockLLMClient().generate_itinerary_json(_req())

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"response": valid_json})

    with httpx.Client(transport=httpx.MockTransport(handler)) as fake_http:
        ollama = OllamaLLMClient(http_client=fake_http)
        out = ollama.generate_itinerary_json(_req())
    assert json.loads(out)["destination"] == "Jaipur"


class _RetryAndRepairFakeLLM(LLMClient):
    provider_name = "fake-ai"

    def __init__(self) -> None:
        self.gen_calls = 0
        self.repair_calls = 0

    def generate_itinerary_json(self, request, *, verified_places=None, weather_hint=None, feedback=None) -> str:
        self.gen_calls += 1
        if self.gen_calls == 1:
            return "{not valid json"
        # Return an itinerary with an intentional insufficient travel time error
        bad = {
            "title": "Tight Trip",
            "destination": request.destination,
            "summary": "Needs repair",
            "generated_by": "fake-ai",
            "days": [
                {
                    "day_number": 1,
                    "date": request.start_date.isoformat(),
                    "theme": "Day 1",
                    "activities": [
                        {
                            "id": "a1", "name": "Point A", "start_time": "09:00", "end_time": "10:30",
                            "duration_minutes": 90, "latitude": 26.90, "longitude": 75.78, "source": "ai_suggested",
                        },
                        {
                            "id": "a2", "name": "Far Point B", "start_time": "10:35", "end_time": "12:00",
                            "duration_minutes": 85, "latitude": 27.08, "longitude": 75.95, "source": "ai_suggested",
                        },
                    ],
                }
            ],
        }
        return json.dumps(bad)

    def repair_itinerary_json(self, request: TripRequest, itinerary: Itinerary, issues: list[Issue]) -> str:
        self.repair_calls += 1
        fixed = itinerary.model_copy(deep=True)
        fixed.days[0].activities[1] = fixed.days[0].activities[1].model_copy(
            update={"start_time": "12:30", "end_time": "14:00"}
        )
        return fixed.model_dump_json()

    def generate_companion_patch_json(self, request, itinerary, instruction) -> str:
        return "{}"

    def generate_hidden_gems_json(self, destination, interests) -> str:
        return "{}"


def test_planner_retries_invalid_json_and_runs_repair_loop():
    fake = _RetryAndRepairFakeLLM()
    plan = generate_trip_plan(_req(), fake)
    assert fake.gen_calls == 2  # initial invalid + 1 retry
    assert fake.repair_calls == 1  # Reality Checker error triggered 1 repair
    assert plan.reality_report.repair_attempted is True
    assert plan.reality_report.verdict == "realistic"
    assert plan.provider_used == "fake-ai"
