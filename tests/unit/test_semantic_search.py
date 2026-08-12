"""Unit tests for SemanticSearchEngine — all I/O is mocked."""
from unittest.mock import MagicMock

import pytest

from app.search.models import SearchQuery, SearchResponse
from app.search.semantic_search import SemanticSearchEngine
from app.services.vector_store import SearchResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_result(score: float, file_name: str = "manual.pdf", page: int = 1) -> SearchResult:
    return SearchResult(
        text="sample text",
        score=score,
        file_path=f"/docs/{file_name}",
        file_name=file_name,
        page=page,
        title="",
        chunk_index=0,
    )


def _make_engine(
    embed_return: list[float] | None = None,
    query_return: list[SearchResult] | None = None,
) -> SemanticSearchEngine:
    embedder = MagicMock()
    embedder.embed.return_value = embed_return or [0.1, 0.2, 0.3]

    store = MagicMock()
    store.query.return_value = query_return or []

    return SemanticSearchEngine(embedder=embedder, store=store)


# ---------------------------------------------------------------------------
# Basic behaviour
# ---------------------------------------------------------------------------

def test_search_returns_search_response() -> None:
    engine = _make_engine(query_return=[_make_result(0.85)])
    response = engine.search(SearchQuery(query="test query"))
    assert isinstance(response, SearchResponse)


def test_search_returns_correct_results() -> None:
    results = [_make_result(0.9), _make_result(0.7)]
    engine = _make_engine(query_return=results)
    response = engine.search(SearchQuery(query="test"))
    assert response.total_found == 2
    assert response.results == results


def test_search_records_original_query() -> None:
    engine = _make_engine()
    response = engine.search(SearchQuery(query="VSS sensor Toyota"))
    assert response.query == "VSS sensor Toyota"


def test_search_records_positive_search_time() -> None:
    engine = _make_engine(query_return=[_make_result(0.8)])
    response = engine.search(SearchQuery(query="test"))
    assert response.search_time_ms >= 0


# ---------------------------------------------------------------------------
# Score threshold filtering
# ---------------------------------------------------------------------------

def test_search_filters_below_threshold() -> None:
    results = [_make_result(0.9), _make_result(0.5), _make_result(0.3)]
    engine = _make_engine(query_return=results)
    response = engine.search(SearchQuery(query="q", score_threshold=0.6))
    assert response.total_found == 1
    assert response.results[0].score == 0.9


def test_search_threshold_zero_keeps_all() -> None:
    results = [_make_result(0.1), _make_result(0.9)]
    engine = _make_engine(query_return=results)
    response = engine.search(SearchQuery(query="q", score_threshold=0.0))
    assert response.total_found == 2


def test_search_threshold_one_keeps_only_perfect_match() -> None:
    results = [_make_result(1.0), _make_result(0.99)]
    engine = _make_engine(query_return=results)
    response = engine.search(SearchQuery(query="q", score_threshold=1.0))
    assert response.total_found == 1
    assert response.results[0].score == 1.0


# ---------------------------------------------------------------------------
# top_k forwarding
# ---------------------------------------------------------------------------

def test_search_forwards_top_k_to_store() -> None:
    engine = _make_engine()
    engine.search(SearchQuery(query="q", top_k=10))
    engine._store.query.assert_called_once()
    _, kwargs = engine._store.query.call_args
    assert kwargs["n_results"] == 10


# ---------------------------------------------------------------------------
# Filter forwarding
# ---------------------------------------------------------------------------

def test_search_forwards_filters_to_store() -> None:
    engine = _make_engine()
    engine.search(SearchQuery(query="q", filters={"file_name": "manual.pdf"}))
    _, kwargs = engine._store.query.call_args
    assert kwargs["where"] == {"file_name": "manual.pdf"}


def test_search_converts_multi_key_filters_to_and_where() -> None:
    engine = _make_engine()
    engine.search(
        SearchQuery(
            query="q",
            filters={"file_name": "manual.pdf", "page": 10},
        )
    )
    _, kwargs = engine._store.query.call_args
    assert kwargs["where"] == {
        "$and": [
            {"file_name": "manual.pdf"},
            {"page": 10},
        ]
    }


def test_search_passes_none_where_when_no_filters() -> None:
    engine = _make_engine()
    engine.search(SearchQuery(query="q", filters={}))
    _, kwargs = engine._store.query.call_args
    assert kwargs["where"] is None


# ---------------------------------------------------------------------------
# Embedding delegation
# ---------------------------------------------------------------------------

def test_search_embeds_stripped_query() -> None:
    engine = _make_engine()
    engine.search(SearchQuery(query="  Toyota P0500  "))
    engine._embedder.embed.assert_called_once_with("Toyota P0500")


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def test_search_raises_on_empty_query() -> None:
    engine = _make_engine()
    with pytest.raises(ValueError, match="must not be empty"):
        engine.search(SearchQuery(query=""))


def test_search_raises_on_whitespace_only_query() -> None:
    engine = _make_engine()
    with pytest.raises(ValueError, match="must not be empty"):
        engine.search(SearchQuery(query="   "))


# ---------------------------------------------------------------------------
# search_text convenience wrapper
# ---------------------------------------------------------------------------

def test_search_text_delegates_to_search() -> None:
    results = [_make_result(0.88)]
    engine = _make_engine(query_return=results)
    response = engine.search_text("Oil pressure sensor", top_k=3, score_threshold=0.5)
    assert response.total_found == 1
    assert response.query == "Oil pressure sensor"


def test_search_text_raises_on_empty_string() -> None:
    engine = _make_engine()
    with pytest.raises(ValueError):
        engine.search_text("")


# ---------------------------------------------------------------------------
# Empty collection
# ---------------------------------------------------------------------------

def test_search_returns_empty_response_when_store_has_no_results() -> None:
    engine = _make_engine(query_return=[])
    response = engine.search(SearchQuery(query="anything"))
    assert response.total_found == 0
    assert response.results == []
