"""Trip planning orchestration service.

Flow: generate -> validate (1 retry on invalid JSON) -> reality check
      -> optional repair loop (1 revision if errors exist) -> re-check -> budget.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from pydantic import ValidationError

from app.ai.base import LLMClient, LLMError, LLMQuotaError
from app.ai.mock import MockLLMClient
from app.schemas import Itinerary, TripPlan, TripRequest
from app.services.budget import calculate_budget
from app.services.reality_checker import check_itinerary

logger = logging.getLogger(__name__)


def extract_json_object(raw_text: str) -> str:
    """Strip optional markdown code fences around a JSON object."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    # Fall back to slicing first '{' .. last '}' if model added prose
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return text[start : end + 1]
    return text


def parse_and_validate_itinerary(raw_json: str, expected_provider: str) -> Itinerary:
    """Validate raw JSON from an LLM against the Itinerary Pydantic schema."""
    cleaned = extract_json_object(raw_json)
    data = json.loads(cleaned)
    itinerary = Itinerary.model_validate(data)
    if not itinerary.generated_by:
        itinerary.generated_by = expected_provider
    return itinerary


def generate_trip_plan(
    request: TripRequest,
    llm_client: LLMClient,
    *,
    fallback_client: LLMClient | None = None,
    verified_places: list[dict[str, Any]] | None = None,
    weather_summary: list[dict[str, Any]] | None = None,
    enable_repair: bool = True,
) -> TripPlan:
    """Orchestrate full itinerary generation, validation, repair, check, and budget."""
    fallback = fallback_client or MockLLMClient()
    active_client = llm_client
    fallback_message: str | None = None

    weather_hint: str | None = None
    if weather_summary:
        rainy = [w for w in weather_summary if w.get("is_rainy")]
        if rainy:
            dates = ", ".join(str(w.get("date")) for w in rainy[:3])
            weather_hint = f"Rain likely on {dates}; include indoor options."

    def _call_with_retry(client: LLMClient) -> Itinerary:
        last_err: Exception | None = None
        feedback: str | None = None
        for attempt in range(2):  # Initial try + 1 retry on invalid JSON/schema
            raw = client.generate_itinerary_json(
                request,
                verified_places=verified_places,
                weather_hint=weather_hint,
                feedback=feedback,
            )
            try:
                return parse_and_validate_itinerary(raw, client.provider_name)
            except (json.JSONDecodeError, ValidationError) as exc:
                last_err = exc
                logger.warning(
                    "LLM returned invalid itinerary JSON (provider=%s, attempt=%d): %s",
                    client.provider_name,
                    attempt + 1,
                    exc,
                )
                feedback = (
                    f"Previous JSON failed validation: {exc}. "
                    "Return ONLY valid JSON matching the exact schema."
                )
        raise LLMError(f"Invalid itinerary JSON after retry: {last_err}")

    try:
        itinerary = _call_with_retry(active_client)
    except (LLMQuotaError, LLMError) as exc:
        if active_client.provider_name == fallback.provider_name:
            raise
        logger.warning(
            "Falling back from %s to %s due to error: %s",
            active_client.provider_name,
            fallback.provider_name,
            exc,
        )
        fallback_message = (
            f"'{active_client.provider_name}' was unavailable ({exc}). "
            "Showing offline mock itinerary instead."
        )
        active_client = fallback
        itinerary = _call_with_retry(active_client)

    # First Reality Check
    reality = check_itinerary(itinerary, pace=request.pace, repair_attempted=False)
    has_errors = any(issue.severity == "error" for issue in reality.issues)

    # Generate -> Check -> Repair Loop (1 revision if errors are present)
    if enable_repair and has_errors:
        logger.info(
            "Reality Checker found %d error(s); attempting one repair pass.",
            sum(1 for i in reality.issues if i.severity == "error"),
        )
        try:
            repaired_raw = active_client.repair_itinerary_json(request, itinerary, reality.issues)
            repaired_itinerary = parse_and_validate_itinerary(
                repaired_raw, active_client.provider_name
            )
            repaired_reality = check_itinerary(
                repaired_itinerary, pace=request.pace, repair_attempted=True
            )
            # Keep repaired version if it did not make score worse
            if repaired_reality.score >= reality.score:
                itinerary = repaired_itinerary
                reality = repaired_reality
            else:
                reality.repair_attempted = True
        except Exception as exc:
            logger.warning("Repair pass failed, keeping original itinerary: %s", exc)
            reality.repair_attempted = True

    budget = calculate_budget(request, itinerary)
    if fallback_message is not None:
        generation_status = "fallback"
    elif active_client.provider_name == "mock":
        generation_status = "mock"
    else:
        generation_status = "ai"

    return TripPlan(
        request=request,
        itinerary=itinerary,
        reality_report=reality,
        budget_report=budget,
        provider_used=active_client.provider_name,
        generation_status=generation_status,
        fallback_message=fallback_message,
        weather_summary=weather_summary or [],
    )
