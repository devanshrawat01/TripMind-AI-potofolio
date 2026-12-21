"""Authentication business logic."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import User
from app.schemas import AuthTokenResponse, UserLoginRequest, UserRegisterRequest, UserResponse
from app.security import create_access_token, hash_password, verify_password


def register_user(db: Session, payload: UserRegisterRequest) -> AuthTokenResponse:
    """Create a new user account and immediately issue a JWT."""
    email_normalized = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email_normalized))
    if existing:
        raise AppError(409, "EMAIL_EXISTS", "An account with this email already exists.")

    user = User(
        email=email_normalized,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthTokenResponse(access_token=token, user=UserResponse.model_validate(user))


def login_user(db: Session, payload: UserLoginRequest) -> AuthTokenResponse:
    """Verify credentials and return a signed JWT."""
    email_normalized = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email_normalized))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise AppError(401, "INVALID_CREDENTIALS", "Incorrect email or password.")

    token = create_access_token(user.id, user.email)
    return AuthTokenResponse(access_token=token, user=UserResponse.model_validate(user))
