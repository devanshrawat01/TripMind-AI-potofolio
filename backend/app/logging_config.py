"""Structured logging configuration that redacts API keys, JWTs, and secrets."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone

SENSITIVE_TOKENS = ("password", "secret", "api_key", "authorization", "token")
_GOOGLE_KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")
_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def redact_sensitive(text: str) -> str:
    """Redact common API key and Bearer token patterns before emitting logs."""
    cleaned = _GOOGLE_KEY_RE.sub("[REDACTED_GOOGLE_KEY]", text)
    cleaned = _BEARER_RE.sub("Bearer [REDACTED_TOKEN]", cleaned)
    lowered = cleaned.lower()
    for tok in SENSITIVE_TOKENS:
        if f"{tok}=" in lowered or f'"{tok}"' in lowered:
            return "[REDACTED: message contained sensitive key]"
    return cleaned


class StructuredFormatter(logging.Formatter):
    """Formats log records as single-line JSON for easy inspection in prod/CI."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_sensitive(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = redact_sensitive(self.formatException(record.exc_info))
        return json.dumps(payload)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON formatting."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())
    root.handlers = [handler]
