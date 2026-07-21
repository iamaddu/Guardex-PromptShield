"""Tests for the health check endpoint."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_returns_ok() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "PromptShield API"


def test_root_endpoint_returns_metadata() -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert "PromptShield API" in body["message"]
    assert body["docs_url"] == "/docs"


def test_unknown_route_returns_404_with_error_envelope() -> None:
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["status"] == "error"
    assert "detail" in body
