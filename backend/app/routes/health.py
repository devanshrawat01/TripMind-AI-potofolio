"""Health and integration readiness endpoint."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import check_db_connection, get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", summary="Service health and provider readiness check")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return service status, database connectivity, and configured integration providers.

    Never exposes API keys or secrets.
    """
    settings = get_settings()
    db_ok = check_db_connection(db)
    active_provider = settings.effective_llm_provider
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "llm_provider": active_provider,
        "llm_configured": settings.llm_configured,
        "gemini_model": settings.effective_gemini_model if active_provider == "gemini" else None,
        "weather_provider": settings.weather_provider,
        "geocoding_provider": settings.geocoding_provider,
        "routing_provider": "osrm",
        "database": "connected" if db_ok else "unreachable",
    }
