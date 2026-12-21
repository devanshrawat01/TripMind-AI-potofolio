"""Google Gemini free-tier REST client with retry/backoff on HTTP 429."""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from app.ai.base import LLMClient, LLMError, LLMQuotaError
from app.ai.prompts.companion import build_companion_prompt
from app.ai.prompts.discovery import build_discovery_prompt
from app.ai.prompts.itinerary import build_itinerary_prompt
from app.ai.prompts.repair import build_repair_prompt
from app.schemas import Issue, Itinerary, TripRequest

logger = logging.getLogger(__name__)


class GeminiLLMClient(LLMClient):
    """Calls Gemini `generateContent` REST endpoint with JSON output mode."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.5,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds
        self._http_client = http_client

    def _call(self, prompt: str) -> str:
        if not self.api_key:
            raise LLMError("LLM_API_KEY is missing for Gemini provider.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "responseMimeType": "application/json",
            },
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
                    raise LLMQuotaError("Gemini free-tier quota or rate limit exceeded (HTTP 429).")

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
                if not parts or "text" not in parts[0]:
                    raise LLMError("Gemini response missing text content.")
                return str(parts[0]["text"])
            except LLMQuotaError:
                raise
            except LLMError:
                raise
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(self.backoff_base_seconds * (2**attempt))
                    continue
                raise LLMError(f"Gemini request failed: {type(exc).__name__}", retryable=True) from exc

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
            )
        )

    def repair_itinerary_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        issues: list[Issue],
    ) -> str:
        return self._call(build_repair_prompt(request, itinerary, issues))

    def generate_companion_patch_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        instruction: str,
    ) -> str:
        return self._call(build_companion_prompt(request, itinerary, instruction))

    def generate_hidden_gems_json(self, destination: str, interests: list[str]) -> str:
        return self._call(build_discovery_prompt(destination, interests))
