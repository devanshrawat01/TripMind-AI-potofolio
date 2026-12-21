"""Exports FastAPI OpenAPI specification to docs/openapi.json."""

from __future__ import annotations

import json
from pathlib import Path

from app.main import app


def export() -> Path:
    out_path = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    spec = app.openapi()
    out_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return out_path


if __name__ == "__main__":
    path = export()
    print(f"Exported OpenAPI spec to {path}")
