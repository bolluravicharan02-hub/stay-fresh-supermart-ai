"""Tests for Stage 1 system endpoints."""

from fastapi.testclient import TestClient


def test_health_endpoint_returns_liveness_payload(client: TestClient) -> None:
    """Health endpoint returns a successful liveness response and request ID."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "stay-fresh-ai-invoice-automation"
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Correlation-ID"]
    assert response.headers["X-Process-Time-Ms"]


def test_version_endpoint_returns_application_metadata(client: TestClient) -> None:
    """Version endpoint returns the configured application metadata."""
    response = client.get("/api/v1/version")

    assert response.status_code == 200
    assert response.json()["version"] == "0.1.0"
    assert response.json()["environment"] == "development"
