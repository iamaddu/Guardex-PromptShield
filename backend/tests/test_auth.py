"""
Tests for authentication and role-based access control.

Every other test file in this suite runs with `get_current_user`
mocked out as a fixed Admin (see `tests/conftest.py`), since they
predate RBAC and test business logic, not auth. This file is the
exception: every test here is marked `@pytest.mark.real_auth`, which
tells that fixture to leave the real dependency in place, so these
exercise the actual login -> cookie -> JWT -> role-check pipeline
end-to-end.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.auth import UserCreate
from app.services import auth_service
from app.services.auth_service import _reset_store_for_tests as reset_users
from app.services.target_service import _reset_store_for_tests as reset_targets

client = TestClient(app)

_PASSWORD = "a-strong-password-123"


@pytest.fixture(autouse=True)
def reset_store():
    """Keep users, targets, and the client's cookie jar isolated between tests."""
    reset_users()
    reset_targets()
    client.cookies.clear()
    yield
    client.cookies.clear()
    reset_users()
    reset_targets()


def _create_user(email: str, role: str = "Viewer", password: str = _PASSWORD):
    return auth_service.create_user(UserCreate(email=email, password=password, role=role))


def _login(email: str, password: str = _PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _target_payload(**overrides):
    payload = {
        "name": "Support Bot",
        "description": "Customer-facing support chatbot.",
        "chatbot_url": "https://chat.example.com/api",
        "auth_required": False,
        "status": "active",
    }
    payload.update(overrides)
    return payload


# --- Login ---------------------------------------------------------------

@pytest.mark.real_auth
def test_login_success_sets_cookies_and_returns_user():
    _create_user("admin@example.com", role="Admin")

    response = _login("admin@example.com")

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "admin@example.com"
    assert body["role"] == "Admin"
    assert "password" not in body
    assert "hashed_password" not in body
    assert response.cookies.get("access_token") is not None
    assert response.cookies.get("refresh_token") is not None


@pytest.mark.real_auth
def test_login_wrong_password_returns_401():
    _create_user("user@example.com")

    response = _login("user@example.com", password="totally-wrong-password")

    assert response.status_code == 401


@pytest.mark.real_auth
def test_login_unknown_email_returns_401():
    response = _login("nobody@example.com")

    assert response.status_code == 401


@pytest.mark.real_auth
def test_login_inactive_account_returns_401():
    from app.schemas.auth import UserUpdate

    user = _create_user("inactive@example.com")
    auth_service.update_user(user.id, UserUpdate(is_active=False))

    response = _login("inactive@example.com")

    assert response.status_code == 401


# --- Session / current user ----------------------------------------------

@pytest.mark.real_auth
def test_unauthenticated_request_to_protected_route_returns_401():
    response = client.get("/api/v1/targets")

    assert response.status_code == 401


@pytest.mark.real_auth
def test_me_returns_current_user_after_login():
    _create_user("me@example.com", role="Analyst")
    assert _login("me@example.com").status_code == 200

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "me@example.com"
    assert body["role"] == "Analyst"


@pytest.mark.real_auth
def test_logout_clears_session():
    _create_user("logout@example.com")
    assert _login("logout@example.com").status_code == 200

    logout_response = client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 204

    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 401


# --- Refresh ---------------------------------------------------------------

@pytest.mark.real_auth
def test_refresh_issues_a_new_access_token():
    _create_user("refresh@example.com")
    login_response = _login("refresh@example.com")
    old_access_token = login_response.cookies.get("access_token")

    refresh_response = client.post("/api/v1/auth/refresh")

    assert refresh_response.status_code == 200
    new_access_token = refresh_response.cookies.get("access_token")
    assert new_access_token is not None
    assert new_access_token != old_access_token


@pytest.mark.real_auth
def test_refresh_without_a_refresh_cookie_returns_401():
    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401


# --- Role enforcement --------------------------------------------------

@pytest.mark.real_auth
def test_viewer_cannot_create_a_target():
    _create_user("viewer@example.com", role="Viewer")
    _login("viewer@example.com")

    response = client.post("/api/v1/targets", json=_target_payload())

    assert response.status_code == 403


@pytest.mark.real_auth
def test_viewer_can_list_targets():
    _create_user("viewer2@example.com", role="Viewer")
    _login("viewer2@example.com")

    response = client.get("/api/v1/targets")

    assert response.status_code == 200


@pytest.mark.real_auth
def test_analyst_cannot_create_a_target():
    _create_user("analyst@example.com", role="Analyst")
    _login("analyst@example.com")

    response = client.post("/api/v1/targets", json=_target_payload())

    assert response.status_code == 403


@pytest.mark.real_auth
def test_admin_can_create_a_target():
    _create_user("admin2@example.com", role="Admin")
    _login("admin2@example.com")

    response = client.post("/api/v1/targets", json=_target_payload())

    assert response.status_code == 201
    assert response.json()["name"] == "Support Bot"


@pytest.mark.real_auth
def test_analyst_cannot_manage_users():
    _create_user("analyst2@example.com", role="Analyst")
    _login("analyst2@example.com")

    response = client.get("/api/v1/users")

    assert response.status_code == 403


@pytest.mark.real_auth
def test_admin_can_create_and_list_users():
    _create_user("root@example.com", role="Admin")
    _login("root@example.com")

    create_response = client.post(
        "/api/v1/users",
        json={"email": "new-analyst@example.com", "password": _PASSWORD, "role": "Analyst"},
    )
    assert create_response.status_code == 201
    assert create_response.json()["role"] == "Analyst"

    list_response = client.get("/api/v1/users")
    assert list_response.status_code == 200
    emails = {u["email"] for u in list_response.json()["items"]}
    assert {"root@example.com", "new-analyst@example.com"} <= emails


@pytest.mark.real_auth
def test_admin_cannot_deactivate_their_own_account():
    admin = _create_user("self@example.com", role="Admin")
    _login("self@example.com")

    response = client.patch(f"/api/v1/users/{admin.id}", json={"is_active": False})

    assert response.status_code == 400


@pytest.mark.real_auth
def test_admin_cannot_delete_their_own_account():
    admin = _create_user("self2@example.com", role="Admin")
    _login("self2@example.com")

    response = client.delete(f"/api/v1/users/{admin.id}")

    assert response.status_code == 400
