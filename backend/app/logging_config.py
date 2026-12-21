"""Structured logging configuration that avoids leaking sensitive fields."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

SENSITIVE_TOKENS = ("password", "secret", "api_key", "authorization", "token")


class StructuredFormatter(logging.Formatter):
    """Formats log records as single-line JSON for easy inspection in prod/CI."""

    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        lowered = message.lower()
        for tok in SENSITIVE_TOKENS:
            if f"{tok}=" in lowered or f'"{tok}"' in lowered:
                message = "[REDACTED: message contained sensitive key]"
                break

        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON formatting."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredFormatter())
    root.handlers = [handler]
