"""Google Gemini official REST client with structured responseSchema, timeouts & 429 backoff."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from app.ai.base import LLMAuthError, LLMClient, LLMError, LLMQuotaError
from app.ai.prompts.companion import build_companion_prompt
from app.ai.prompts.discovery import build_discovery_prompt
from app.ai.prompts.itinerary import build_itinerary_prompt
from app.ai.prompts.repair import build_repair_prompt
from app.schemas import Issue, Itinerary, TripRequest

logger = logging.getLogger(__name__)

# Gemini-compatible JSON response schema for guaranteed structured Itinerary output
ITINERARY_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "required": ["title", "destination", "summary", "days"],
    "properties": {
        "title": {"type": "STRING"},
        "destination": {"type": "STRING"},
        "summary": {"type": "STRING"},
        "generated_by": {"type": "STRING"},
        "notice": {"type": "STRING"},
        "days": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "required": ["day_number", "date", "theme", "activities"],
                "properties": {
                    "day_number": {"type": "INTEGER"},
                    "date": {"type": "STRING"},
                    "theme": {"type": "STRING"},
                    "meal_suggestion": {"type": "STRING"},
                    "accommodation_suggestion": {"type": "STRING"},
                    "travel_suggestion": {"type": "STRING"},
                    "travel_notes": {"type": "STRING"},
                    "activities": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "required": [
                                "id",
                                "name",
                                "category",
                                "start_time",
                                "end_time",
                                "duration_minutes",
                                "estimated_cost_inr",
                                "latitude",
                                "longitude",
                                "is_outdoor",
                                "source",
                            ],
                            "properties": {
                                "id": {"type": "STRING"},
                                "name": {"type": "STRING"},
                                "category": {
                                    "type": "STRING",
                                    "enum": [
                                        "sightseeing",
                                        "food",
                                        "nature",
                                        "culture",
                                        "shopping",
                                        "adventure",
                                        "nightlife",
                                        "relaxation",
                                        "transit",
                                    ],
                                },
                                "description": {"type": "STRING"},
                                "suggested_location": {"type": "STRING"},
                                "start_time": {"type": "STRING"},
                                "end_time": {"type": "STRING"},
                                "duration_minutes": {"type": "INTEGER"},
                                "estimated_cost_inr": {"type": "NUMBER"},
                                "cost_label": {"type": "STRING"},
                                "latitude": {"type": "NUMBER"},
                                "longitude": {"type": "NUMBER"},
                                "is_outdoor": {"type": "BOOLEAN"},
                                "source": {"type": "STRING", "enum": ["verified", "ai_suggested"]},
                                "tips": {"type": "STRING"},
                            },
                        },
                    },
                },
            },
        },
    },
}

COMPANION_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "required": ["assistant_message", "operations"],
    "properties": {
        "assistant_message": {"type": "STRING"},
        "operations": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "required": ["op", "day_number"],
                "properties": {
                    "op": {"type": "STRING", "enum": ["add", "remove", "move", "replace"]},
                    "day_number": {"type": "INTEGER"},
                    "target_day_number": {"type": "INTEGER"},
                    "activity_id": {"type": "STRING"},
                    "reason": {"type": "STRING"},
                    "activity": {
                        "type": "OBJECT",
                        "properties": {
                            "id": {"type": "STRING"},
                            "name": {"type": "STRING"},
                            "category": {
                                "type": "STRING",
                                "enum": [
                                    "sightseeing",
                                    "food",
                                    "nature",
                                    "culture",
                                    "shopping",
                                    "adventure",
                                    "nightlife",
                                    "relaxation",
                                    "transit",
                                ],
                            },
                            "description": {"type": "STRING"},
                            "suggested_location": {"type": "STRING"},
                            "start_time": {"type": "STRING"},
                            "end_time": {"type": "STRING"},
                            "duration_minutes": {"type": "INTEGER"},
                            "estimated_cost_inr": {"type": "NUMBER"},
                            "cost_label": {"type": "STRING"},
                            "latitude": {"type": "NUMBER"},
                            "longitude": {"type": "NUMBER"},
                            "is_outdoor": {"type": "BOOLEAN"},
                            "source": {"type": "STRING", "enum": ["verified", "ai_suggested"]},
                            "tips": {"type": "STRING"},
                        },
                    },
                },
            },
        },
    },
}


class GeminiLLMClient(LLMClient):
    """Calls Google Gemini Generative Language REST endpoint with schema enforcement."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        timeout_seconds: float = 35.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.6,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.model = model.strip() or "gemini-3.5-flash-lite"
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds
        self._http_client = http_client

    def _call(self, prompt: str, *, response_schema: dict[str, Any] | None = None) -> str:
        if not self.api_key:
            raise LLMAuthError("GEMINI_API_KEY is missing for Gemini provider.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        gen_config: dict[str, Any] = {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        }
        if response_schema is not None:
            gen_config["responseSchema"] = response_schema

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_config,
        }
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                if self._http_client is not None:
                    resp = self._http_client.post(
                        url, json=payload, headers=headers, timeout=self.timeout_seconds
                    )
                else:
                    with httpx.Client(timeout=self.timeout_seconds) as client:
                        resp = client.post(url, json=payload, headers=headers)

                if resp.status_code == 429:
                    if attempt < self.max_retries:
                        sleep_for = self.backoff_base_seconds * (2**attempt)
                        logger.warning("Gemini returned 429; retrying in %.2fs", sleep_for)
                        time.sleep(sleep_for)
                        continue
                    raise LLMQuotaError(
                        "Gemini API quota or rate limit exceeded (HTTP 429)."
                    )

                if resp.status_code in (401, 403):
                    raise LLMAuthError(
                        f"Gemini API rejected credentials (HTTP {resp.status_code}). Check GEMINI_API_KEY."
                    )

                if resp.status_code == 400:
                    body_text = resp.text.lower()
                    if "api_key_invalid" in body_text or "api key not valid" in body_text:
                        raise LLMAuthError(
                            "Gemini API key is invalid. Check GEMINI_API_KEY in your .env file."
                        )
                    raise LLMError(
                        f"Gemini API rejected request (HTTP 400). Check GEMINI_MODEL='{self.model}'.",
                        status_code=400,
                    )

                if resp.status_code == 404:
                    raise LLMError(
                        f"Gemini model '{self.model}' was not found or is unavailable (HTTP 404). "
                        "Update GEMINI_MODEL in .env (e.g. 'gemini-3.5-flash-lite').",
                        status_code=404,
                    )

                if resp.status_code >= 500 and attempt < self.max_retries:
                    time.sleep(self.backoff_base_seconds * (2**attempt))
                    continue

                if resp.status_code >= 400:
                    raise LLMError(
                        f"Gemini API returned HTTP {resp.status_code}.",
                        status_code=resp.status_code,
                    )

                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    raise LLMError("Gemini returned no candidates.")
                parts = candidates[0].get("content", {}).get("parts") or []
                # Skip internal reasoning parts on thinking models; prefer actual JSON/text output
                text_parts = [
                    str(p["text"])
                    for p in parts
                    if isinstance(p, dict) and "text" in p and not p.get("thought")
                ]
                if not text_parts:
                    raise LLMError("Gemini response missing text content.")
                return text_parts[-1]
            except (LLMQuotaError, LLMAuthError, LLMError):
                raise
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(self.backoff_base_seconds * (2**attempt))
                    continue
                raise LLMError(
                    f"Gemini request failed: {type(exc).__name__}", retryable=True
                ) from exc

        raise LLMError(f"Gemini request failed after retries: {last_error}")

    def generate_itinerary_json(
        self,
        request: TripRequest,
        *,
        verified_places: list[dict[str, Any]] | None = None,
        weather_hint: str | None = None,
        feedback: str | None = None,
    ) -> str:
        return self._call(
            build_itinerary_prompt(
                request,
                verified_places=verified_places,
                weather_hint=weather_hint,
                feedback=feedback,
            ),
            response_schema=ITINERARY_RESPONSE_SCHEMA,
        )

    def repair_itinerary_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        issues: list[Issue],
    ) -> str:
        return self._call(
            build_repair_prompt(request, itinerary, issues),
            response_schema=ITINERARY_RESPONSE_SCHEMA,
        )

    def generate_companion_patch_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        instruction: str,
    ) -> str:
        return self._call(
            build_companion_prompt(request, itinerary, instruction),
            response_schema=COMPANION_RESPONSE_SCHEMA,
        )

    def generate_hidden_gems_json(self, destination: str, interests: list[str]) -> str:
        return self._call(build_discovery_prompt(destination, interests))
