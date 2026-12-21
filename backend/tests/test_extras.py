"""Tests for Phase H extras (share link, checklist, compare, budget slider) and security headers."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_get_headers, sample_trip_payload


def test_share_link_checklist_compare_and_budget_slider(api_client: TestClient):
    headers = register_and_get_headers(api_client, "pro@example.com")
    t1 = api_client.post(
        "/api/trips",
        json=sample_trip_payload(destination="Jaipur", budget_inr=45000, budget_tier="mid"),
        headers=headers,
    ).json()
    t2 = api_client.post(
        "/api/trips",
        json=sample_trip_payload(destination="Goa", budget_inr=25000, budget_tier="budget"),
        headers=headers,
    ).json()

    # Share link (public read-only access without auth)
    share = api_client.post(f"/api/trips/{t1['id']}/share", headers=headers)
    assert share.status_code == 200
    token = share.json()["share_token"]
    public_res = api_client.get(f"/api/public/trips/{token}")
    assert public_res.status_code == 200
    assert public_res.json()["destination"] == "Jaipur"
    assert api_client.get("/api/public/trips/does-not-exist").status_code == 404

    # Packing checklist (includes rain gear because FakeWeatherClient returns rainy=True)
    cl = api_client.get(f"/api/trips/{t1['id']}/checklist", headers=headers)
    assert cl.status_code == 200
    labels = " ".join(i["label"].lower() for i in cl.json())
    assert "umbrella" in labels or "rain" in labels

    # Side-by-side compare
    cmp_res = api_client.post(
        "/api/trips/compare",
        json={"trip_id_a": t1["id"], "trip_id_b": t2["id"]},
        headers=headers,
    )
    assert cmp_res.status_code == 200
    assert "winners" in cmp_res.json()
    assert cmp_res.json()["trip_a"]["destination"] == "Jaipur"
    assert cmp_res.json()["trip_b"]["destination"] == "Goa"

    # Budget slider live re-optimization
    reopt = api_client.post(
        f"/api/trips/{t1['id']}/reoptimize-budget",
        json={"budget_inr": 12000, "apply": True},
        headers=headers,
    )
    assert reopt.status_code == 200
    assert reopt.json()["target_budget_inr"] == 12000
    assert reopt.json()["is_estimate"] is True


def test_security_headers_and_validation_error_format(api_client: TestClient):
    res = api_client.get("/api/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"

    bad = api_client.post("/api/trips/generate", json={"destination": "X"})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "VALIDATION_ERROR"
