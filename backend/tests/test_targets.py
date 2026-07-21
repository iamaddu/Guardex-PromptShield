"""Tests for the Target Management endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.target_service import _reset_store_for_tests

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_store():
    """Keep the in-memory target store isolated between tests."""
    _reset_store_for_tests()
    yield
    _reset_store_for_tests()


def _sample_payload(**overrides):
    payload = {
        "name": "Support Bot",
        "description": "Customer-facing support chatbot.",
        "chatbot_url": "https://chat.example.com/api",
        "auth_required": False,
        "status": "active",
    }
    payload.update(overrides)
    return payload


def test_list_targets_empty() -> None:
    response = client.get("/api/v1/targets")

    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["count"] == 0


def test_create_target() -> None:
    response = client.post("/api/v1/targets", json=_sample_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Support Bot"
    assert body["status"] == "active"
    assert "id" in body and "created_at" in body


def test_create_target_rejects_invalid_url() -> None:
    response = client.post(
        "/api/v1/targets", json=_sample_payload(chatbot_url="not-a-url")
    )

    assert response.status_code == 422


def test_create_target_rejects_short_name() -> None:
    response = client.post("/api/v1/targets", json=_sample_payload(name="A"))

    assert response.status_code == 422


def test_update_target() -> None:
    created = client.post("/api/v1/targets", json=_sample_payload()).json()

    response = client.put(
        f"/api/v1/targets/{created['id']}",
        json={"status": "inactive", "name": "Support Bot v2"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "inactive"
    assert body["name"] == "Support Bot v2"
    # Unchanged fields are preserved.
    assert body["chatbot_url"] == created["chatbot_url"]


def test_update_missing_target_returns_404() -> None:
    response = client.put("/api/v1/targets/does-not-exist", json={"status": "inactive"})

    assert response.status_code == 404


def test_delete_target() -> None:
    created = client.post("/api/v1/targets", json=_sample_payload()).json()

    delete_response = client.delete(f"/api/v1/targets/{created['id']}")
    assert delete_response.status_code == 204

    list_response = client.get("/api/v1/targets")
    assert list_response.json()["count"] == 0


def test_delete_missing_target_returns_404() -> None:
    response = client.delete("/api/v1/targets/does-not-exist")

    assert response.status_code == 404
