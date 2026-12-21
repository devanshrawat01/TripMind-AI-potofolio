"""Typed application settings loaded from environment variables / `.env`."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "testing", "production"] = "development"
    app_name: str = "TripMind AI"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./tripmind.db"

    jwt_secret_key: str = Field(default="dev-only-change-me-in-production-tripmind-ai-secret-key")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    auth_rate_limit_per_minute: int = 20

    llm_provider: Literal["mock", "gemini", "ollama"] = "mock"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.0-flash"
    llm_timeout_seconds: float = 30.0

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    open_meteo_base_url: str = "https://api.open-meteo.com/v1"
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    overpass_base_url: str = "https://overpass-api.de/api/interpreter"
    geo_user_agent: str = "TripMindAI/1.0 (student-portfolio-project; contact: local@example.com)"
    external_api_timeout_seconds: float = 12.0
    cache_ttl_seconds: int = 3600

    demo_mode: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
