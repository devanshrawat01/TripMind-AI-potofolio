"""SQLAlchemy 2.x database engine, Base, and session dependency."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.is_sqlite else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection(db: Session | None = None) -> bool:
    """Return True if the database answers a simple SELECT 1."""
    try:
        if db is not None:
            db.execute(text("SELECT 1"))
            return True
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            return True
    except Exception:
        return False


def init_db() -> None:
    """Create tables if they do not exist (handy for local quickstart/tests)."""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
