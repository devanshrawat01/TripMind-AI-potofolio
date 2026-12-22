"""Typed application settings loaded from environment variables / `.env`."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
DEFAULT_SQLITE_URL = f"sqlite:///{(BACKEND_DIR / 'tripmind.db').as_posix()}"
DEV_JWT_PLACEHOLDER = "dev-only-change-me-in-production-tripmind-ai-secret-key"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "testing", "production"] = "development"
    app_name: str = "TripMind AI"
    app_version: str = "1.1.0"
    log_level: str = "INFO"

    # Anchored to backend/tripmind.db by default so CWD differences never create split DBs
    database_url: str = DEFAULT_SQLITE_URL

    @field_validator("database_url", mode="before")
    @classmethod
    def default_blank_database_url(cls, value: object) -> str:
        if value is None or (isinstance(value, str) and not value.strip()):
            return DEFAULT_SQLITE_URL
        return str(value).strip()

    jwt_secret_key: str = Field(default=DEV_JWT_PLACEHOLDER)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    auth_rate_limit_per_minute: int = 20

    # AI Provider configuration (supports both GEMINI_* and legacy LLM_* env names)
    llm_provider: Literal["mock", "gemini", "ollama"] = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 35.0
    llm_max_retries: int = 2

    # Optional local Ollama server
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Real Weather (Open-Meteo requires no API key; WEATHER_API_KEY reserved for future providers)
    weather_provider: Literal["open-meteo"] = "open-meteo"
    weather_api_key: str = ""
    open_meteo_base_url: str = "https://api.open-meteo.com/v1"

    # Real Geocoding & Places (Nominatim/Overpass require no API key)
    geocoding_provider: Literal["nominatim"] = "nominatim"
    geocoding_api_key: str = ""
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    overpass_base_url: str = "https://overpass-api.de/api/interpreter"
    overpass_fallback_urls: str = (
        "https://overpass.openstreetmap.fr/api/interpreter,"
        "https://overpass.kumi.systems/api/interpreter"
    )
    geo_user_agent: str = "TripMindAI/1.1 (portfolio-travel-planner; contact: admin@tripmind.local)"

    # Real Road Routing (OSRM)
    osrm_base_url: str = "https://router.project-osrm.org"

    external_api_timeout_seconds: float = 12.0
    external_api_max_retries: int = 1
    cache_ttl_seconds: int = 3600

    demo_mode: bool = False

    @property
    def overpass_url_list(self) -> list[str]:
        urls = [self.overpass_base_url.strip()]
        for u in self.overpass_fallback_urls.split(","):
            cleaned = u.strip()
            if cleaned and cleaned not in urls:
                urls.append(cleaned)
        return [u for u in urls if u]

    @property
    def effective_gemini_api_key(self) -> str:
        """Prefer GEMINI_API_KEY, falling back to legacy LLM_API_KEY."""
        return (self.gemini_api_key or self.llm_api_key).strip()

    @property
    def effective_gemini_model(self) -> str:
        """Prefer GEMINI_MODEL, falling back to legacy LLM_MODEL or gemini-3.5-flash-lite."""
        return (self.llm_model or self.gemini_model or "gemini-3.5-flash-lite").strip()

    @property
    def effective_llm_provider(self) -> Literal["mock", "gemini", "ollama"]:
        """Auto-enable Gemini if GEMINI_API_KEY is explicitly set and provider wasn't forced to ollama."""
        if self.llm_provider == "ollama":
            return "ollama"
        if self.llm_provider == "gemini":
            return "gemini"
        if self.gemini_api_key.strip():
            return "gemini"
        return "mock"

    @property
    def llm_configured(self) -> bool:
        provider = self.effective_llm_provider
        if provider == "gemini":
            return bool(self.effective_gemini_api_key)
        if provider == "ollama":
            return bool(self.ollama_base_url.strip())
        return True

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    def validate_production_safety(self) -> list[str]:
        """Return security warnings when running in production mode."""
        warnings: list[str] = []
        if self.app_env == "production":
            if self.jwt_secret_key == DEV_JWT_PLACEHOLDER or len(self.jwt_secret_key) < 32:
                warnings.append("JWT_SECRET_KEY is weak or still using the development default.")
            if "*" in self.cors_origin_list:
                warnings.append("CORS_ORIGINS should not use wildcard '*' in production.")
        for w in warnings:
            logger.warning("Security config warning: %s", w)
        return warnings


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    settings = Settings()
    settings.validate_production_safety()
    return settings
