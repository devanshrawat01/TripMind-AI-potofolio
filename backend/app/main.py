"""TripMind AI FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.config import get_settings
from app.database import init_db
from app.errors import register_error_handlers
from app.limiter import limiter
from app.logging_config import setup_logging
from app.routes import auth, discovery, health, public, trips

settings = get_settings()
setup_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema on startup (and optional demo seed)."""
    init_db()
    if settings.demo_mode:
        try:
            from scripts.seed_demo import seed_demo_data

            seed_demo_data()
        except Exception:
            pass
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="TripMind AI API",
        version=settings.app_version,
        description=(
            "Zero-cost AI travel planning platform with a deterministic Travel Reality Checker, "
            "INR budget estimator/optimizer, AI Travel Companion patch editor, Open-Meteo weather "
            "adaptation, and OpenStreetMap (Nominatim/Overpass) discovery.\n\n"
            "**Honesty guarantees:** All costs are clearly labelled as estimates. "
            "Places are marked `verified` only when returned by OpenStreetMap APIs."
        ),
        lifespan=lifespan,
    )

    # Rate limiting
    application.state.limiter = limiter
    application.add_middleware(SlowAPIMiddleware)

    # Basic security response headers
    @application.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # CORS added last so it wraps outermost (ensures CORS headers on errors & preflights)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # Global consistent JSON error handlers
    register_error_handlers(application)

    # Register routers
    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(trips.router)
    application.include_router(discovery.router)
    application.include_router(public.router)

    return application


app = create_app()
