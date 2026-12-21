"""Abstract LLM provider interface and shared error types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.schemas import Issue, Itinerary, TripRequest


class LLMError(Exception):
    """Base error raised when an LLM provider fails."""

    def __init__(self, message: str, *, status_code: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class LLMAuthError(LLMError):
    """Raised when provider API credentials are missing or invalid (non-retryable)."""

    def __init__(self, message: str = "LLM API key is invalid or unauthorized."):
        super().__init__(message, status_code=401, retryable=False)


class LLMQuotaError(LLMError):
    """Raised on HTTP 429 / quota exhaustion."""

    def __init__(self, message: str = "LLM quota or rate limit exceeded (HTTP 429)."):
        super().__init__(message, status_code=429, retryable=True)


class LLMClient(ABC):
    """Common interface implemented by Mock, Gemini, and Ollama providers."""

    provider_name: str = "base"

    @abstractmethod
    def generate_itinerary_json(
        self,
        request: TripRequest,
        *,
        verified_places: list[dict[str, Any]] | None = None,
        weather_hint: str | None = None,
        feedback: str | None = None,
    ) -> str:
        """Return raw JSON string matching the `Itinerary` Pydantic schema."""

    @abstractmethod
    def repair_itinerary_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        issues: list[Issue],
    ) -> str:
        """Return a repaired raw JSON string fixing Reality Checker errors."""

    @abstractmethod
    def generate_companion_patch_json(
        self,
        request: TripRequest,
        itinerary: Itinerary,
        instruction: str,
    ) -> str:
        """Return raw JSON string matching `CompanionPatchPlan`."""

    @abstractmethod
    def generate_hidden_gems_json(
        self,
        destination: str,
        interests: list[str],
    ) -> str:
        """Return raw JSON string with AI-suggested hidden gems and alternative destinations."""
