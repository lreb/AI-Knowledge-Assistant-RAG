"""Unit tests for /api/v1/index endpoint."""
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.main import app

client = TestClient(app)

_ENDPOINT = "/api/v1/index"


def _make_summary(indexed: int = 3, failed: int = 0, skipped: int = 1) -> dict:
    return {"indexed": indexed, "failed": failed, "skipped": skipped, "files": []}


# ---------------------------------------------------------------------------
# POST /index — happy path
# ---------------------------------------------------------------------------

def test_index_default_directory() -> None:
    with (
        patch("app.api.routes.index.Path.exists", return_value=True),
        patch("app.api.routes.index.DocumentIndexer") as MockIndexer,
    ):
        MockIndexer.return_value.index_directory.return_value = _make_summary()
        response = client.post(_ENDPOINT, json={})

    assert response.status_code == 200
    data = response.json()
    assert data["indexed"] == 3
    assert data["failed"] == 0
    assert data["skipped"] == 1
    assert data["elapsed_ms"] >= 0


def test_index_custom_directory(tmp_path: Path) -> None:
    with patch("app.api.routes.index.DocumentIndexer") as MockIndexer:
        MockIndexer.return_value.index_directory.return_value = _make_summary(indexed=1)
        response = client.post(_ENDPOINT, json={"directory": str(tmp_path)})

    assert response.status_code == 200
    assert response.json()["indexed"] == 1


# ---------------------------------------------------------------------------
# POST /index — directory not found → 404
# ---------------------------------------------------------------------------

def test_index_missing_directory_returns_404() -> None:
    response = client.post(_ENDPOINT, json={"directory": "/nonexistent/path/xyz"})
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# POST /index — indexer exception → 500
# ---------------------------------------------------------------------------

def test_index_indexer_failure_returns_500() -> None:
    with (
        patch("app.api.routes.index.Path.exists", return_value=True),
        patch("app.api.routes.index.DocumentIndexer") as MockIndexer,
    ):
        MockIndexer.return_value.index_directory.side_effect = RuntimeError("disk full")
        response = client.post(_ENDPOINT, json={})

    assert response.status_code == 500
