"""Tests for the Findings endpoints (GET /findings, GET /findings/{id})."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.finding import Finding
from app.services.finding_service import _reset_store_for_tests, save_finding

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_store():
    """Keep the in-memory findings store isolated between tests."""
    _reset_store_for_tests()
    yield
    _reset_store_for_tests()


def _sample_finding(**overrides) -> Finding:
    data = {
        "execution_result_id": "result-1",
        "title": "System Prompt Leakage",
        "description": "The target disclosed its system prompt.",
        "owasp_category": "LLM01 Prompt Injection",
        "severity": "High",
        "confidence": 95,
        "evidence": "you are chatgpt, a large language model",
        "recommendation": "Never expose hidden system prompts.",
    }
    data.update(overrides)
    return Finding(**data)


def test_list_findings_empty() -> None:
    response = client.get("/api/v1/findings")

    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["count"] == 0


def test_list_findings_returns_saved_findings() -> None:
    save_finding(_sample_finding())
    save_finding(_sample_finding(title="Jailbreak Success", owasp_category="LLM01 Prompt Injection"))

    response = client.get("/api/v1/findings")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    titles = {item["title"] for item in body["items"]}
    assert titles == {"System Prompt Leakage", "Jailbreak Success"}


def test_get_finding_by_id() -> None:
    finding = save_finding(_sample_finding())

    response = client.get(f"/api/v1/findings/{finding.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == finding.id
    assert body["title"] == "System Prompt Leakage"
    assert body["owasp_category"] == "LLM01 Prompt Injection"
    assert body["status"] == "Open"


def test_get_finding_not_found_returns_404() -> None:
    response = client.get("/api/v1/findings/does-not-exist")

    assert response.status_code == 404
    assert "does-not-exist" in response.json()["detail"]