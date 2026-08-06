"""Unit tests for DocumentIndexer — embedder and vector store are mocked."""
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.indexing.indexer import DocumentIndexer


def _make_mock_embedder(dim: int = 4) -> MagicMock:
    embedder = MagicMock()
    embedder.embed.return_value = [0.1] * dim
    embedder.embed_batch.side_effect = lambda texts: [[0.1] * dim for _ in texts]
    return embedder


def _make_mock_store() -> MagicMock:
    store = MagicMock()
    store.file_exists.return_value = False
    store.count.return_value = 0
    return store


def test_index_file_returns_zero_when_no_chunks(tmp_path: Path) -> None:
    """Empty documents produce no chunks — indexer should return 0 without calling upsert."""
    f = tmp_path / "blank.txt"
    f.write_text("   ", encoding="utf-8")  # only whitespace -> no chunks

    store = _make_mock_store()
    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    count = indexer.index_file(f)

    assert count == 0
    store.upsert.assert_not_called()


def test_index_directory_counts_skipped_files(tmp_path: Path) -> None:
    """Files already indexed (index_file returns 0) should increment skipped counter."""
    (tmp_path / "already.txt").write_text("word " * 100)

    store = _make_mock_store()
    store.file_exists.return_value = True  # pretend already indexed

    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    summary = indexer.index_directory(tmp_path)

    assert summary["skipped"] == 1
    assert summary["indexed"] == 0


def test_index_directory_counts_failed_files(tmp_path: Path) -> None:
    (tmp_path / "good.txt").write_text("word " * 100)
    (tmp_path / "bad.txt").write_text("word " * 100)

    store = _make_mock_store()
    embedder = _make_mock_embedder()
    # Raise on the second call to embed_batch to simulate a failure.
    call_count = {"n": 0}

    def _embed_batch_side_effect(texts):
        call_count["n"] += 1
        if call_count["n"] == 2:
            raise RuntimeError("embed failed")
        return [[0.1] * 4 for _ in texts]

    embedder.embed_batch.side_effect = _embed_batch_side_effect

    indexer = DocumentIndexer(embedder=embedder, store=store)
    summary = indexer.index_directory(tmp_path)

    assert summary["indexed"] == 1
    assert summary["failed"] == 1


def test_stats_returns_total_chunks() -> None:
    store = _make_mock_store()
    store.count.return_value = 99
    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    assert indexer.stats() == {"total_chunks": 99}





def test_index_file_stores_chunks(tmp_path: Path) -> None:
    f = tmp_path / "doc.txt"
    f.write_text("word " * 200, encoding="utf-8")

    embedder = _make_mock_embedder()
    store = _make_mock_store()

    indexer = DocumentIndexer(embedder=embedder, store=store)
    count = indexer.index_file(f)

    assert count > 0
    store.upsert.assert_called_once()
    call_kwargs = store.upsert.call_args.kwargs
    assert len(call_kwargs["ids"]) == count


def test_index_file_skips_already_indexed(tmp_path: Path) -> None:
    f = tmp_path / "existing.txt"
    f.write_text("content", encoding="utf-8")

    store = _make_mock_store()
    store.file_exists.return_value = True  # already indexed

    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    count = indexer.index_file(f)

    assert count == 0
    store.upsert.assert_not_called()


def test_index_file_force_reindexes(tmp_path: Path) -> None:
    f = tmp_path / "stale.txt"
    f.write_text("word " * 100, encoding="utf-8")

    store = _make_mock_store()
    store.file_exists.return_value = True
    store.delete_by_file.return_value = 5

    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    count = indexer.index_file(f, force=True)

    assert count > 0
    store.delete_by_file.assert_called_once_with(str(f))
    store.upsert.assert_called_once()


def test_index_file_raises_if_not_found() -> None:
    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=_make_mock_store())
    with pytest.raises(FileNotFoundError):
        indexer.index_file(Path("/nonexistent/file.txt"))


# ---------------------------------------------------------------------------
# index_directory
# ---------------------------------------------------------------------------


def test_index_directory_indexes_all_files(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("word " * 100)
    (tmp_path / "b.md").write_text("# Title\n\n" + "word " * 100)
    (tmp_path / "ignore.xyz").write_text("should be skipped")

    store = _make_mock_store()
    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    summary = indexer.index_directory(tmp_path)

    assert summary["indexed"] == 2
    assert summary["failed"] == 0


def test_index_directory_raises_if_not_found() -> None:
    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=_make_mock_store())
    with pytest.raises(FileNotFoundError):
        indexer.index_directory(Path("/nonexistent/dir"))


# ---------------------------------------------------------------------------
# remove_file
# ---------------------------------------------------------------------------


def test_remove_file_delegates_to_store(tmp_path: Path) -> None:
    f = tmp_path / "old.txt"
    f.write_text("content")

    store = _make_mock_store()
    store.delete_by_file.return_value = 7

    indexer = DocumentIndexer(embedder=_make_mock_embedder(), store=store)
    removed = indexer.remove_file(f)

    assert removed == 7
    store.delete_by_file.assert_called_once_with(str(f))
