"""Factory selecting the active LLM provider from application settings."""

from __future__ import annotations

from app.ai.base import LLMClient
from app.ai.gemini import GeminiLLMClient
from app.ai.mock import MockLLMClient
from app.ai.ollama import OllamaLLMClient
from app.config import get_settings


def get_llm_client() -> LLMClient:
    """Return configured LLMClient implementation based on LLM_PROVIDER env var."""
    settings = get_settings()
    if settings.llm_provider == "gemini" and settings.llm_api_key.strip():
        return GeminiLLMClient(
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    if settings.llm_provider == "ollama":
        return OllamaLLMClient(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    return MockLLMClient()
