"""Unit tests for OllamaLLMClient — all HTTP is mocked."""
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.rag.llm_client import OllamaLLMClient


def _make_client() -> OllamaLLMClient:
    return OllamaLLMClient(base_url="http://localhost:11434", model="qwen3:8b")


# ---------------------------------------------------------------------------
# generate — happy path
# ---------------------------------------------------------------------------

def test_generate_returns_response_text() -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "42 is the answer."}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.post", return_value=mock_response):
        client = _make_client()
        result = client.generate("What is the answer?")

    assert result == "42 is the answer."


def test_generate_sends_correct_payload() -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "ok"}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.post", return_value=mock_response) as mock_post:
        _make_client().generate("test prompt")

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs[0][1]
    # httpx.post(url, json=...) — check positional/keyword
    _, kwargs = call_kwargs
    assert kwargs["json"]["model"] == "qwen3:8b"
    assert kwargs["json"]["prompt"] == "test prompt"
    assert kwargs["json"]["stream"] is False


# ---------------------------------------------------------------------------
# generate — error handling
# ---------------------------------------------------------------------------

def test_generate_raises_on_http_error() -> None:
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    exc = httpx.HTTPStatusError("error", request=MagicMock(), response=mock_response)
    mock_response.raise_for_status.side_effect = exc

    with patch("httpx.post", return_value=mock_response):
        with pytest.raises(RuntimeError, match="Ollama LLM request failed"):
            _make_client().generate("test")


def test_generate_raises_on_connection_error() -> None:
    with patch("httpx.post", side_effect=httpx.ConnectError("refused")):
        with pytest.raises(RuntimeError, match="Cannot reach Ollama"):
            _make_client().generate("test")


# ---------------------------------------------------------------------------
# generate_stream — happy path
# ---------------------------------------------------------------------------

def test_generate_stream_yields_tokens() -> None:
    import json

    lines = [
        json.dumps({"response": "Hello", "done": False}),
        json.dumps({"response": " world", "done": False}),
        json.dumps({"response": "!", "done": True}),
    ]

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.iter_lines.return_value = iter(lines)
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("httpx.stream", return_value=mock_response):
        tokens = list(_make_client().generate_stream("hi"))

    assert tokens == ["Hello", " world", "!"]


def test_generate_stream_stops_on_done() -> None:
    import json

    lines = [
        json.dumps({"response": "A", "done": False}),
        json.dumps({"response": "", "done": True}),
        json.dumps({"response": "B", "done": False}),  # should not be yielded
    ]

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.iter_lines.return_value = iter(lines)
    mock_response.__enter__ = MagicMock(return_value=mock_response)
    mock_response.__exit__ = MagicMock(return_value=False)

    with patch("httpx.stream", return_value=mock_response):
        tokens = list(_make_client().generate_stream("hi"))

    assert "B" not in tokens
