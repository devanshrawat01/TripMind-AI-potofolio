"""AI Travel Companion service: validated patch application with diff generation."""

from __future__ import annotations

import json
import logging

from pydantic import ValidationError

from app.ai.base import LLMClient, LLMError, LLMQuotaError
from app.ai.mock import MockLLMClient
from app.schemas import (
    CompanionPatchPlan,
    DiffItem,
    Itinerary,
    PatchOperation,
    TripRequest,
)
from app.services.planner import extract_json_object

logger = logging.getLogger(__name__)


def apply_patch_operations(
    itinerary: Itinerary,
    operations: list[PatchOperation],
) -> tuple[Itinerary, list[DiffItem]]:
    """Deterministically apply validated add/remove/move/replace operations."""
    updated = itinerary.model_copy(deep=True)
    day_map = {day.day_number: day for day in updated.days}
    diff: list[DiffItem] = []

    for op in operations:
        day = day_map.get(op.day_number)
        if not day:
            diff.append(
                DiffItem(
                    op="skipped",
                    day_number=op.day_number,
                    summary=f"Skipped {op.op}: Day {op.day_number} does not exist.",
                )
            )
            continue

        if op.op == "add" and op.activity is not None:
            # Ensure unique activity id inside the itinerary
            existing_ids = {a.id for d in updated.days for a in d.activities}
            act = op.activity
            if act.id in existing_ids:
                act = act.model_copy(update={"id": f"{act.id}-{len(existing_ids) + 1}"})
            day.activities.append(act)
            day.activities.sort(key=lambda a: a.start_time)
            diff.append(
                DiffItem(
                    op="add",
                    day_number=day.day_number,
                    activity_name=act.name,
                    summary=f"Added '{act.name}' ({act.start_time}-{act.end_time}) to Day {day.day_number}.",
                )
            )

        elif op.op == "remove" and op.activity_id:
            idx = next(
                (i for i, a in enumerate(day.activities) if a.id == op.activity_id),
                None,
            )
            if idx is not None:
                removed = day.activities.pop(idx)
                diff.append(
                    DiffItem(
                        op="remove",
                        day_number=day.day_number,
                        activity_name=removed.name,
                        summary=f"Removed '{removed.name}' from Day {day.day_number}.",
                    )
                )

        elif op.op == "move" and op.activity_id and op.target_day_number:
            target_day = day_map.get(op.target_day_number)
            idx = next(
                (i for i, a in enumerate(day.activities) if a.id == op.activity_id),
                None,
            )
            if target_day and idx is not None:
                moved = day.activities.pop(idx)
                target_day.activities.append(moved)
                target_day.activities.sort(key=lambda a: a.start_time)
                diff.append(
                    DiffItem(
                        op="move",
                        day_number=target_day.day_number,
                        activity_name=moved.name,
                        summary=(
                            f"Moved '{moved.name}' from Day {day.day_number} "
                            f"to Day {target_day.day_number}."
                        ),
                    )
                )

        elif op.op == "replace" and op.activity_id and op.activity is not None:
            idx = next(
                (i for i, a in enumerate(day.activities) if a.id == op.activity_id),
                None,
            )
            if idx is not None:
                old = day.activities[idx]
                day.activities[idx] = op.activity
                day.activities.sort(key=lambda a: a.start_time)
                diff.append(
                    DiffItem(
                        op="replace",
                        day_number=day.day_number,
                        activity_name=op.activity.name,
                        summary=(
                            f"Replaced '{old.name}' with '{op.activity.name}' "
                            f"on Day {day.day_number}."
                        ),
                    )
                )

    return updated, diff


def modify_itinerary_with_companion(
    request: TripRequest,
    itinerary: Itinerary,
    instruction: str,
    llm_client: LLMClient,
    *,
    fallback_client: LLMClient | None = None,
) -> tuple[Itinerary, str, list[DiffItem], str, str | None]:
    """Ask LLM for a structured patch, validate it, apply deterministically."""
    fallback = fallback_client or MockLLMClient()
    active_client = llm_client
    fallback_message: str | None = None

    def _request_patch(client: LLMClient) -> CompanionPatchPlan:
        raw = client.generate_companion_patch_json(request, itinerary, instruction)
        cleaned = extract_json_object(raw)
        return CompanionPatchPlan.model_validate(json.loads(cleaned))

    try:
        patch_plan = _request_patch(active_client)
    except (LLMQuotaError, LLMError, json.JSONDecodeError, ValidationError) as exc:
        if active_client.provider_name == fallback.provider_name:
            raise
        logger.warning("Companion fallback from %s to mock: %s", active_client.provider_name, exc)
        fallback_message = (
            f"'{active_client.provider_name}' was unavailable ({exc}). "
            "Applied offline mock companion edit instead."
        )
        active_client = fallback
        patch_plan = _request_patch(active_client)

    updated, diff = apply_patch_operations(itinerary, patch_plan.operations)
    return (
        updated,
        patch_plan.assistant_message,
        diff,
        active_client.provider_name,
        fallback_message,
    )
