"""Unit tests for /api/v1/search endpoint."""
import json
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.api.main import app
from app.search.models import SearchResponse
from app.services.vector_store import SearchResult

client = TestClient(app)

_ENDPOINT = "/api/v1/search"


def _make_result(file_name: str = "manual.pdf", score: float = 0.85) -> SearchResult:
    return SearchResult(
        text="Some relevant text chunk.",
        score=score,
        file_path=f"/docs/{file_name}",
        file_name=file_name,
        page=10,
        title="",
        chunk_index=0,
    )


def _make_search_response(results: list[SearchResult] | None = None) -> SearchResponse:
    results = results if results is not None else [_make_result()]
    return SearchResponse(
        query="test query",
        results=results,
        total_found=len(results),
        search_time_ms=12.5,
    )


# ---------------------------------------------------------------------------
# POST /search — happy path
# ---------------------------------------------------------------------------

def test_search_returns_results() -> None:
    sr = _make_search_response()
    with patch("app.api.routes.search.SemanticSearchEngine") as MockEngine:
        MockEngine.return_value.search.return_value = sr
        response = client.post(_ENDPOINT, json={"query": "Toyota P0500"})

    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "test query"
    assert data["total_found"] == 1
    assert data["results"][0]["file_name"] == "manual.pdf"
    assert data["results"][0]["score"] == 0.85


def test_search_empty_results() -> None:
    sr = _make_search_response(results=[])
    with patch("app.api.routes.search.SemanticSearchEngine") as MockEngine:
        MockEngine.return_value.search.return_value = sr
        response = client.post(_ENDPOINT, json={"query": "nothing here"})

    assert response.status_code == 200
    assert response.json()["total_found"] == 0
    assert response.json()["results"] == []


# ---------------------------------------------------------------------------
# POST /search — validation errors
# ---------------------------------------------------------------------------

def test_search_empty_query_returns_422() -> None:
    response = client.post(_ENDPOINT, json={"query": ""})
    assert response.status_code == 422


def test_search_missing_query_returns_422() -> None:
    response = client.post(_ENDPOINT, json={})
    assert response.status_code == 422


def test_search_rejects_object_filter_values_with_clear_message() -> None:
    response = client.post(
        _ENDPOINT,
        json={
            "query": "Toyota P0500",
            "filters": {"file_name": {}},
        },
    )
    assert response.status_code == 422
    assert "filters values must be string/number/boolean and not object." in json.dumps(
        response.json()["detail"]
    )


def test_search_rejects_unknown_filter_key_with_clear_message() -> None:
    response = client.post(
        _ENDPOINT,
        json={
            "query": "Toyota P0500",
            "filters": {"additionalProp1": "test"},
        },
    )
    assert response.status_code == 422
    assert "filters keys must be one of:" in json.dumps(response.json()["detail"])


# ---------------------------------------------------------------------------
# POST /search — runtime error → 503
# ---------------------------------------------------------------------------

def test_search_runtime_error_returns_503() -> None:
    with patch("app.api.routes.search.SemanticSearchEngine") as MockEngine:
        MockEngine.return_value.search.side_effect = RuntimeError("ChromaDB unavailable")
        response = client.post(_ENDPOINT, json={"query": "test"})

    assert response.status_code == 503
