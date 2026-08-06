"""Tests for VectorStore — chromadb is fully mocked."""
from unittest.mock import MagicMock, patch

import pytest

from app.services.vector_store import SearchResult, VectorStore


def _make_mock_collection(count: int = 0) -> MagicMock:
    col = MagicMock()
    col.name = "test_collection"
    col.count.return_value = count
    return col


def _make_store(collection: MagicMock | None = None) -> VectorStore:
    """Build a VectorStore with a fully mocked ChromaDB client."""
    col = collection or _make_mock_collection()
    with patch("app.services.vector_store.chromadb.PersistentClient") as mock_client:
        mock_client.return_value.get_or_create_collection.return_value = col
        store = VectorStore(persist_dir="/tmp/fake", collection_name="test")
    store._collection = col
    return store


# ---------------------------------------------------------------------------
# __init__
# ---------------------------------------------------------------------------


def test_init_creates_persistent_client() -> None:
    col = _make_mock_collection(count=5)
    with patch("app.services.vector_store.chromadb.PersistentClient") as mock_client:
        mock_client.return_value.get_or_create_collection.return_value = col
        store = VectorStore(persist_dir="/tmp/chroma", collection_name="kb")

    mock_client.assert_called_once_with(path="/tmp/chroma")
    assert store.count() == 5


# ---------------------------------------------------------------------------
# upsert
# ---------------------------------------------------------------------------


def test_upsert_delegates_to_collection() -> None:
    store = _make_store()
    store.upsert(
        ids=["id1", "id2"],
        embeddings=[[0.1], [0.2]],
        documents=["doc1", "doc2"],
        metadatas=[{"file_path": "a"}, {"file_path": "b"}],
    )
    store._collection.upsert.assert_called_once()


# ---------------------------------------------------------------------------
# delete_by_file
# ---------------------------------------------------------------------------


def test_delete_by_file_removes_matching_chunks() -> None:
    col = _make_mock_collection()
    col.get.return_value = {"ids": ["id1", "id2", "id3"]}
    store = _make_store(col)

    removed = store.delete_by_file("/docs/manual.pdf")

    assert removed == 3
    col.delete.assert_called_once_with(ids=["id1", "id2", "id3"])


def test_delete_by_file_returns_zero_when_nothing_found() -> None:
    col = _make_mock_collection()
    col.get.return_value = {"ids": []}
    store = _make_store(col)

    removed = store.delete_by_file("/docs/unknown.pdf")

    assert removed == 0
    col.delete.assert_not_called()


# ---------------------------------------------------------------------------
# query
# ---------------------------------------------------------------------------


def test_query_returns_search_results() -> None:
    col = _make_mock_collection()
    col.query.return_value = {
        "documents": [["chunk text here"]],
        "metadatas": [[{
            "file_path": "/docs/manual.pdf",
            "file_name": "manual.pdf",
            "page": 3,
            "title": "Service Manual",
            "chunk_index": 5,
        }]],
        "distances": [[0.2]],
    }
    store = _make_store(col)

    results = store.query(query_embedding=[0.1, 0.2], n_results=1)

    assert len(results) == 1
    r = results[0]
    assert isinstance(r, SearchResult)
    assert r.text == "chunk text here"
    assert r.file_name == "manual.pdf"
    assert r.page == 3
    assert r.score == pytest.approx(0.9)   # 1 - 0.2/2


def test_query_uses_default_top_k() -> None:
    col = _make_mock_collection()
    col.query.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
    store = _make_store(col)
    store.query(query_embedding=[0.0])

    call_kwargs = col.query.call_args.kwargs
    from app.config.settings import settings
    assert call_kwargs["n_results"] == settings.top_k


def test_query_passes_where_filter() -> None:
    col = _make_mock_collection()
    col.query.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
    store = _make_store(col)
    where = {"file_name": "manual.pdf"}
    store.query(query_embedding=[0.0], where=where)

    assert col.query.call_args.kwargs["where"] == where


# ---------------------------------------------------------------------------
# file_exists
# ---------------------------------------------------------------------------


def test_file_exists_returns_true_when_found() -> None:
    col = _make_mock_collection()
    col.get.return_value = {"ids": ["some-id"]}
    store = _make_store(col)
    assert store.file_exists("/docs/manual.pdf") is True


def test_file_exists_returns_false_when_not_found() -> None:
    col = _make_mock_collection()
    col.get.return_value = {"ids": []}
    store = _make_store(col)
    assert store.file_exists("/docs/missing.pdf") is False


# ---------------------------------------------------------------------------
# count
# ---------------------------------------------------------------------------


def test_count_delegates_to_collection() -> None:
    store = _make_store(_make_mock_collection(count=42))
    assert store.count() == 42
