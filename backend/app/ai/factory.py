"""Factory selecting the active LLM provider from application settings."""

from __future__ import annotations

from app.ai.base import LLMClient
from app.ai.gemini import GeminiLLMClient
from app.ai.mock import MockLLMClient
from app.ai.ollama import OllamaLLMClient
from app.config import get_settings


def get_llm_client() -> LLMClient:
    """Return configured LLMClient based on GEMINI_API_KEY / LLM_PROVIDER env vars."""
    settings = get_settings()
    provider = settings.effective_llm_provider
    api_key = settings.effective_gemini_api_key

    if provider == "gemini" and api_key:
        return GeminiLLMClient(
            api_key=api_key,
            model=settings.effective_gemini_model,
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
        )
    if provider == "ollama":
        return OllamaLLMClient(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    return MockLLMClient()
