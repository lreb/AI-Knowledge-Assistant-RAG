"""Unit tests for the text chunker."""
from pathlib import Path

from app.indexing.chunker import IndexableChunk, _split_text, chunk_document
from app.loaders.registry import load_document


def test_split_text_no_whitespace_falls_back_to_hard_cut() -> None:
    """Text with no spaces or newlines forces the split_at = end fallback (line 51)."""
    text = "x" * 500  # no spaces, no newlines
    chunks = _split_text(text, chunk_size=100, overlap=10)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 100


def test_no_text_after_stripping_returns_no_chunks(tmp_path: Path) -> None:
    """A document whose chunks contain only whitespace yields zero IndexableChunks."""
    f = tmp_path / "blank.txt"
    f.write_text("   \n   \n   ", encoding="utf-8")

    doc = load_document(f)
    chunks = chunk_document(doc, chunk_size=100, overlap=10)

    assert chunks == []



def test_short_text_returns_single_chunk() -> None:
    chunks = _split_text("Hello world", chunk_size=100, overlap=20)
    assert chunks == ["Hello world"]


def test_empty_text_returns_empty_list() -> None:
    assert _split_text("", chunk_size=100, overlap=20) == []


def test_long_text_produces_multiple_chunks() -> None:
    text = "word " * 400  # 2000 chars
    chunks = _split_text(text, chunk_size=200, overlap=20)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 210  # small tolerance for word boundaries


def test_chunks_overlap(tmp_path: Path) -> None:
    """Consecutive chunks should share some content due to overlap."""
    text = "alpha beta gamma delta epsilon zeta eta theta iota kappa " * 10
    chunks = _split_text(text, chunk_size=100, overlap=30)
    if len(chunks) > 1:
        # The tail of chunk[0] should appear in chunk[1]
        tail = chunks[0][-20:].strip()
        assert any(tail in c for c in chunks[1:])


# ---------------------------------------------------------------------------
# chunk_document
# ---------------------------------------------------------------------------


def test_chunk_document_txt(tmp_path: Path) -> None:
    f = tmp_path / "manual.txt"
    f.write_text("Section A\n" + "content " * 100, encoding="utf-8")

    doc = load_document(f)
    chunks = chunk_document(doc, chunk_size=200, overlap=20)

    assert len(chunks) >= 1
    for chunk in chunks:
        assert isinstance(chunk, IndexableChunk)
        assert chunk.file_name == "manual.txt"
        assert chunk.text.strip()


def test_chunk_ids_are_unique(tmp_path: Path) -> None:
    f = tmp_path / "doc.txt"
    f.write_text("word " * 500, encoding="utf-8")

    doc = load_document(f)
    chunks = chunk_document(doc, chunk_size=100, overlap=10)

    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids)), "Chunk IDs must be unique"


def test_chunk_ids_are_deterministic(tmp_path: Path) -> None:
    f = tmp_path / "repeat.txt"
    f.write_text("some text content " * 50, encoding="utf-8")

    doc = load_document(f)
    ids_first = [c.id for c in chunk_document(doc)]
    ids_second = [c.id for c in chunk_document(doc)]

    assert ids_first == ids_second


def test_chunk_metadata_propagated(tmp_path: Path) -> None:
    f = tmp_path / "notes.md"
    f.write_text("# Title\n\n" + "content word " * 100, encoding="utf-8")

    doc = load_document(f)
    chunks = chunk_document(doc)

    assert all(c.file_path == str(f) for c in chunks)
    assert all(c.format == "md" for c in chunks)
