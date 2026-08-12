"""Unit tests for the health check endpoint."""
from unittest.mock import MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.api.main import app

client = TestClient(app)


def test_health_ollama_reachable() -> None:
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    with patch("app.api.routes.health.httpx.get", return_value=mock_resp):
        response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["ollama_reachable"] is True
    assert data["version"] == "0.6.0"


def test_health_ollama_unreachable() -> None:
    with patch(
        "app.api.routes.health.httpx.get",
        side_effect=httpx.ConnectError("refused"),
    ):
        response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["ollama_reachable"] is False


def test_health_ollama_bad_status() -> None:
    mock_resp = MagicMock()
    mock_resp.status_code = 500
    with patch("app.api.routes.health.httpx.get", return_value=mock_resp):
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["ollama_reachable"] is False
