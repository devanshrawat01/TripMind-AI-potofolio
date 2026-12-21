"""Optional local Ollama LLM client (zero-cost offline AI)."""

from __future__ import annotations

from typing import Any

import httpx

from app.ai.base import LLMClient, LLMError
from app.ai.prompts.companion import build_companion_prompt
from app.ai.prompts.discovery import build_discovery_prompt
from app.ai.prompts.itinerary import build_itinerary_prompt
from app.ai.prompts.repair import build_repair_prompt
from app.schemas import Issue, Itinerary, TripRequest


class OllamaLLMClient(LLMClient):
    """Calls a locally running Ollama server via `/api/generate`."""

    provider_name = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.2",
        timeout_seconds: float = 45.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._http_client = http_client

    def _call(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        try:
            if self._http_client is not None:
                resp = self._http_client.post(url, json=payload, timeout=self.timeout_seconds)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(url, json=payload)
            if resp.status_code >= 400:
                raise LLMError(
                    f"Ollama server returned HTTP {resp.status_code}.",
                    status_code=resp.status_code,
                )
            data = resp.json()
            text = data.get("response")
            if not text:
                raise LLMError("Ollama returned an empty response.")
            return str(text)
        except LLMError:
            raise
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            raise LLMError(
                f"Could not reach local Ollama server ({type(exc).__name__}).",
                retryable=True,
            ) from exc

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
