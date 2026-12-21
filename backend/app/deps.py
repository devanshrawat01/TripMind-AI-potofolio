"""FastAPI shared dependencies (current authenticated user, LLM client, DB)."""

from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.ai.base import LLMClient
from app.ai.factory import get_llm_client
from app.database import get_db
from app.errors import AppError
from app.models import User
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and verify the currently authenticated user from Bearer JWT."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise AppError(401, "UNAUTHORIZED", "Authentication required. Please log in.")

    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise AppError(401, "INVALID_TOKEN", "Your session token is invalid or expired.")

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise AppError(401, "INVALID_TOKEN", "Invalid token subject.") from exc

    user = db.get(User, user_id)
    if not user:
        raise AppError(401, "USER_NOT_FOUND", "User account no longer exists.")
    return user


def provide_llm_client() -> LLMClient:
    """Dependency returning the configured LLM provider client."""
    return get_llm_client()
