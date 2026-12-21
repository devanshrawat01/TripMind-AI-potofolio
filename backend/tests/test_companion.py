"""Tests for AI Travel Companion deterministic patching and /modify endpoint."""

from fastapi.testclient import TestClient

from app.ai.mock import MockLLMClient
from app.schemas import Activity, Itinerary, PatchOperation, TripRequest
from app.services.companion import apply_patch_operations
from tests.conftest import register_and_get_headers, sample_trip_payload


def test_apply_patch_operations_all_types():
    req = TripRequest(**sample_trip_payload())
    itin = Itinerary.model_validate_json(MockLLMClient().generate_itinerary_json(req))
    day1_first = itin.days[0].activities[0]
    day1_second = itin.days[0].activities[1]

    new_act = Activity(
        id="new-cafe", name="Test Cafe", category="food",
        start_time="19:00", end_time="20:00", duration_minutes=60,
        latitude=26.92, longitude=75.80, is_outdoor=False, source="ai_suggested",
    )
    rep_act = Activity(
        id="rep-museum", name="Replaced Museum", category="culture",
        start_time=day1_second.start_time, end_time=day1_second.end_time,
        duration_minutes=day1_second.duration_minutes,
        latitude=day1_second.latitude, longitude=day1_second.longitude,
        is_outdoor=False, source="ai_suggested",
    )

    ops = [
        PatchOperation(op="add", day_number=1, activity=new_act),
        PatchOperation(op="replace", day_number=1, activity_id=day1_second.id, activity=rep_act),
        PatchOperation(op="move", day_number=1, target_day_number=2, activity_id=day1_first.id),
    ]
    updated, diff = apply_patch_operations(itin, ops)
    assert len(diff) == 3
    assert any(a.id == "new-cafe" for a in updated.days[0].activities)
    assert any(a.id == "rep-museum" for a in updated.days[0].activities)
    assert any(a.id == day1_first.id for a in updated.days[1].activities)

    updated2, diff2 = apply_patch_operations(
        updated, [PatchOperation(op="remove", day_number=1, activity_id="new-cafe")]
    )
    assert len(diff2) == 1
    assert not any(a.id == "new-cafe" for a in updated2.days[0].activities)


def test_modify_endpoint_saves_version_and_returns_diff(api_client: TestClient):
    headers = register_and_get_headers(api_client, "comp@example.com")
    created = api_client.post("/api/trips", json=sample_trip_payload(), headers=headers).json()
    trip_id = created["id"]

    mod_add = api_client.post(
        f"/api/trips/{trip_id}/modify",
        json={"instruction": "Add a nice street food cafe on day 1"},
        headers=headers,
    )
    assert mod_add.status_code == 200
    body = mod_add.json()
    assert len(body["diff"]) >= 1
    assert body["diff"][0]["op"] == "add"
    assert body["trip"]["version_count"] == 2

    mod_rm = api_client.post(
        f"/api/trips/{trip_id}/modify",
        json={"instruction": "Remove the last stop on day 1"},
        headers=headers,
    )
    assert mod_rm.status_code == 200
    assert mod_rm.json()["diff"][0]["op"] == "remove"
    assert mod_rm.json()["trip"]["version_count"] == 3
