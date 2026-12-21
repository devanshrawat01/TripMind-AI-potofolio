"""Tests for Trip CRUD, pagination, version history, and strict ownership checks."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_get_headers, sample_trip_payload


def test_trip_crud_lifecycle_and_versioning(api_client: TestClient):
    headers = register_and_get_headers(api_client, "owner@example.com")

    # Create
    created = api_client.post("/api/trips", json=sample_trip_payload(), headers=headers)
    assert created.status_code == 201, created.text
    trip = created.json()
    trip_id = trip["id"]
    assert trip["destination"] == "Jaipur"
    assert trip["version_count"] == 1
    # Verify OSM fake place was marked verified honestly
    first_act = trip["itinerary_json"]["days"][0]["activities"][0]
    assert first_act["source"] == "verified"
    assert first_act["name"] == "Hawa Mahal"

    # List paginated
    listed = api_client.get("/api/trips?page=1&page_size=5", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert len(listed.json()["items"]) == 1

    # Get
    fetched = api_client.get(f"/api/trips/{trip_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["id"] == trip_id

    # Update title (creates version 2)
    updated = api_client.put(
        f"/api/trips/{trip_id}",
        json={"title": "Royal Jaipur Escape", "change_note": "Renamed trip"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Royal Jaipur Escape"
    assert updated.json()["version_count"] == 2

    versions = api_client.get(f"/api/trips/{trip_id}/versions", headers=headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 2

    # Duplicate
    dup = api_client.post(f"/api/trips/{trip_id}/duplicate", headers=headers)
    assert dup.status_code == 201
    dup_id = dup.json()["id"]
    assert dup_id != trip_id
    assert "(Copy)" in dup.json()["title"]

    # Delete original
    deleted = api_client.delete(f"/api/trips/{trip_id}", headers=headers)
    assert deleted.status_code == 204
    missing = api_client.get(f"/api/trips/{trip_id}", headers=headers)
    assert missing.status_code == 404


def test_ownership_enforcement(api_client: TestClient):
    owner_headers = register_and_get_headers(api_client, "u1@example.com")
    other_headers = register_and_get_headers(api_client, "u2@example.com")

    created = api_client.post("/api/trips", json=sample_trip_payload(), headers=owner_headers)
    trip_id = created.json()["id"]

    # User 2 cannot read, update, duplicate, or delete User 1's trip
    assert api_client.get(f"/api/trips/{trip_id}", headers=other_headers).status_code == 403
    assert api_client.put(
        f"/api/trips/{trip_id}", json={"title": "Hacked"}, headers=other_headers
    ).status_code == 403
    assert api_client.post(f"/api/trips/{trip_id}/duplicate", headers=other_headers).status_code == 403
    assert api_client.delete(f"/api/trips/{trip_id}", headers=other_headers).status_code == 403
    assert api_client.post(
        f"/api/trips/{trip_id}/modify",
        json={"instruction": "Add a cafe"},
        headers=other_headers,
    ).status_code == 403

    # Unauthenticated access rejected
    assert api_client.get("/api/trips").status_code == 401
