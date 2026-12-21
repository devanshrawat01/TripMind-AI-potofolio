"""Prompt template for the generate -> check -> repair loop."""

from __future__ import annotations

import json

from app.schemas import Issue, Itinerary, TripRequest


def build_repair_prompt(
    request: TripRequest,
    itinerary: Itinerary,
    issues: list[Issue],
) -> str:
    issues_payload = [issue.model_dump() for issue in issues]
    return f"""You are TripMind AI. A deterministic Travel Reality Checker found feasibility issues in this itinerary.
Fix the reported issues (especially severity="error" items) while preserving the destination, number of days, and user interests ({", ".join(request.interests)}).

Return ONLY valid JSON matching the exact Itinerary schema (no markdown, no prose).

Issues to fix:
{json.dumps(issues_payload, indent=2)}

Current itinerary JSON:
{itinerary.model_dump_json()}

Repair rules:
1. Keep all activities strictly inside 08:00-21:00.
2. Leave generous travel gaps between consecutive activities based on distance.
3. Reorder or trim activities if a day has excessive travel or backtracking.
4. Keep "cost_label": "estimate" and honest "source" flags ("verified" or "ai_suggested").
"""
