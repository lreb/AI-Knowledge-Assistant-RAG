"""Tests for OllamaEmbedder — httpx is fully mocked."""
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.embeddings.ollama_embedder import OllamaEmbedder


def _mock_response(embedding: list[float]) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.json.return_value = {"embedding": embedding}
    resp.raise_for_status.return_value = None
    return resp


# ---------------------------------------------------------------------------
# embed — happy path
# ---------------------------------------------------------------------------


def test_embed_returns_vector() -> None:
    expected = [0.1, 0.2, 0.3]
    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        mock_post.return_value = _mock_response(expected)
        result = OllamaEmbedder().embed("hello world")
    assert result == expected


def test_embed_passes_model_and_prompt() -> None:
    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        mock_post.return_value = _mock_response([0.0])
        OllamaEmbedder(model="my-model").embed("test")

    call_kwargs = mock_post.call_args.kwargs
    assert call_kwargs["json"]["model"] == "my-model"
    assert call_kwargs["json"]["prompt"] == "test"


# ---------------------------------------------------------------------------
# embed — error paths
# ---------------------------------------------------------------------------


def test_embed_raises_runtime_on_http_error() -> None:
    bad_resp = MagicMock(spec=httpx.Response)
    bad_resp.status_code = 500
    bad_resp.text = "internal error"
    http_err = httpx.HTTPStatusError("err", request=MagicMock(), response=bad_resp)

    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        mock_post.return_value.raise_for_status.side_effect = http_err
        with pytest.raises(RuntimeError, match="500"):
            OllamaEmbedder().embed("text")


def test_embed_raises_runtime_on_connection_error() -> None:
    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        mock_post.side_effect = httpx.ConnectError("refused")
        with pytest.raises(RuntimeError, match="ollama serve"):
            OllamaEmbedder().embed("text")


# ---------------------------------------------------------------------------
# embed_batch
# ---------------------------------------------------------------------------


def test_embed_batch_calls_embed_for_each_text() -> None:
    texts = ["a", "b", "c"]
    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        mock_post.return_value = _mock_response([0.1])
        results = OllamaEmbedder().embed_batch(texts)

    assert len(results) == 3
    assert mock_post.call_count == 3


def test_embed_batch_empty_list_returns_empty() -> None:
    with patch("app.embeddings.ollama_embedder.httpx.post") as mock_post:
        results = OllamaEmbedder().embed_batch([])
    assert results == []
    mock_post.assert_not_called()
