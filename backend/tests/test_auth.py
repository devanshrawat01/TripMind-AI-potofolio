"""Tests for registration, login, JWT validation, and auth error cases."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_get_headers


def test_register_login_and_me_flow(api_client: TestClient):
    headers = register_and_get_headers(api_client, "alice@example.com", "SecurePass123!")

    me = api_client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"
    assert "hashed_password" not in me.json()

    login = api_client.post(
        "/api/auth/login",
        json={"email": "ALICE@example.com", "password": "SecurePass123!"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_duplicate_email_returns_409(api_client: TestClient):
    register_and_get_headers(api_client, "dup@example.com", "SecurePass123!")
    dup = api_client.post(
        "/api/auth/register",
        json={"email": "dup@example.com", "password": "OtherPassword1!", "full_name": "Dup"},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_EXISTS"


def test_invalid_login_and_missing_token_fail_cleanly(api_client: TestClient):
    register_and_get_headers(api_client, "bob@example.com", "CorrectPass123!")
    bad = api_client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword"},
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "INVALID_CREDENTIALS"

    unauth = api_client.get("/api/auth/me")
    assert unauth.status_code == 401

    invalid_tok = api_client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert invalid_tok.status_code == 401
    assert invalid_tok.json()["error"]["code"] == "INVALID_TOKEN"
