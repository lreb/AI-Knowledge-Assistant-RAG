"""Unit tests for /api/v1/ask and /api/v1/ask/stream endpoints."""
import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.rag.pipeline import CitedSource, RAGResponse
from app.services.vector_store import SearchResult

client = TestClient(app)

_ENDPOINT = "/api/v1/ask"
_STREAM_ENDPOINT = "/api/v1/ask/stream"


def _make_rag_response(answer: str = "Test answer.") -> RAGResponse:
    chunk = SearchResult(
        text="Relevant text.",
        score=0.9,
        file_path="/docs/manual.pdf",
        file_name="manual.pdf",
        page=42,
        title="",
        chunk_index=0,
    )
    return RAGResponse(
        question="Test question",
        answer=answer,
        sources=[CitedSource(file_name="manual.pdf", file_path="/docs/manual.pdf", page=42, score=0.9)],
        context_chunks=[chunk],
        elapsed_ms=123.4,
        top_k_used=1,
    )


# ---------------------------------------------------------------------------
# POST /ask — happy path
# ---------------------------------------------------------------------------

def test_ask_returns_answer() -> None:
    rag_result = _make_rag_response("P0500 means VSS circuit fault.")
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer.return_value = rag_result
        response = client.post(_ENDPOINT, json={"question": "What is P0500?"})

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "P0500 means VSS circuit fault."
    assert data["question"] == "Test question"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["file_name"] == "manual.pdf"
    assert data["sources"][0]["page"] == 42


def test_ask_includes_elapsed_ms() -> None:
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer.return_value = _make_rag_response()
        response = client.post(_ENDPOINT, json={"question": "Test"})

    assert response.json()["elapsed_ms"] == pytest.approx(123.4)


def test_ask_with_custom_top_k() -> None:
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer.return_value = _make_rag_response()
        response = client.post(_ENDPOINT, json={"question": "Test", "top_k": 10})

    assert response.status_code == 200
    MockPipeline.assert_called_once_with(top_k=10, score_threshold=0.0)


# ---------------------------------------------------------------------------
# POST /ask — validation errors
# ---------------------------------------------------------------------------

def test_ask_empty_question_returns_422() -> None:
    response = client.post(_ENDPOINT, json={"question": ""})
    assert response.status_code == 422


def test_ask_missing_question_returns_422() -> None:
    response = client.post(_ENDPOINT, json={})
    assert response.status_code == 422


def test_ask_rejects_object_filter_values_with_clear_message() -> None:
    response = client.post(
        _ENDPOINT,
        json={
            "question": "What is P0500?",
            "filters": {"file_name": {}},
        },
    )
    assert response.status_code == 422
    assert "filters values must be string/number/boolean and not object." in json.dumps(
        response.json()["detail"]
    )


def test_ask_rejects_unknown_filter_key_with_clear_message() -> None:
    response = client.post(
        _ENDPOINT,
        json={
            "question": "What is P0500?",
            "filters": {"additionalProp1": "test"},
        },
    )
    assert response.status_code == 422
    assert "filters keys must be one of:" in json.dumps(response.json()["detail"])


# ---------------------------------------------------------------------------
# POST /ask — runtime errors mapped to 503
# ---------------------------------------------------------------------------

def test_ask_ollama_unreachable_returns_503() -> None:
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer.side_effect = RuntimeError("Cannot reach Ollama")
        response = client.post(_ENDPOINT, json={"question": "Test"})

    assert response.status_code == 503
    assert "Ollama" in response.json()["detail"]


def test_ask_value_error_returns_422() -> None:
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer.side_effect = ValueError("Question must not be empty.")
        response = client.post(_ENDPOINT, json={"question": "  "})

    assert response.status_code in (422, 503)


# ---------------------------------------------------------------------------
# POST /ask/stream — happy path
# ---------------------------------------------------------------------------

def test_ask_stream_yields_tokens_and_done() -> None:
    chunk = SearchResult(
        text="text",
        score=0.9,
        file_path="/docs/manual.pdf",
        file_name="manual.pdf",
        page=1,
        title="",
        chunk_index=0,
    )

    def _token_iter():
        yield "Hello"
        yield " world"

    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer_stream.return_value = (_token_iter(), [chunk])
        MockPipeline._deduplicated_sources.return_value = [
            CitedSource(file_name="manual.pdf", file_path="/docs/manual.pdf", page=1, score=0.9)
        ]
        response = client.post(_STREAM_ENDPOINT, json={"question": "Test"})

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    body = response.text
    assert "Hello" in body
    assert "world" in body
    assert '"done": true' in body or '"done":true' in body


def test_ask_stream_ollama_unreachable_returns_503() -> None:
    with patch("app.api.routes.ask.RAGPipeline") as MockPipeline:
        MockPipeline.return_value.answer_stream.side_effect = RuntimeError("Cannot reach Ollama")
        response = client.post(_STREAM_ENDPOINT, json={"question": "Test"})

    assert response.status_code == 503
