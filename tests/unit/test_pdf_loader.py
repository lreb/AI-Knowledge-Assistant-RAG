"""Tests for PdfLoader — fitz (PyMuPDF) is fully mocked."""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.loaders.pdf_loader import PdfLoader
from app.models.document import DocumentFormat


def _make_fitz_page(text: str) -> MagicMock:
    page = MagicMock()
    page.get_text.return_value = text
    return page


def _make_fitz_doc(pages: list[str], metadata: dict | None = None) -> MagicMock:
    doc = MagicMock()
    doc.metadata = metadata or {"title": "Test PDF", "author": "Author"}
    doc.__len__ = lambda self: len(pages)
    doc.__iter__ = lambda self: iter([_make_fitz_page(t) for t in pages])
    doc.__enter__ = lambda self: self
    doc.__exit__ = MagicMock(return_value=False)
    return doc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _loader_with_mock_doc(tmp_path: Path, pages: list[str], metadata: dict | None = None):
    """Create a dummy .pdf file and patch fitz.open to return a mock document."""
    f = tmp_path / "manual.pdf"
    f.write_bytes(b"%PDF-1.4 fake")  # minimal non-empty file
    mock_doc = _make_fitz_doc(pages, metadata)
    return f, mock_doc


# ---------------------------------------------------------------------------
# can_load
# ---------------------------------------------------------------------------


def test_can_load_pdf(tmp_path: Path) -> None:
    loader = PdfLoader()
    assert loader.can_load(tmp_path / "file.pdf")
    assert not loader.can_load(tmp_path / "file.txt")


# ---------------------------------------------------------------------------
# load — happy paths
# ---------------------------------------------------------------------------


def test_load_extracts_text_per_page(tmp_path: Path) -> None:
    f, mock_doc = _loader_with_mock_doc(tmp_path, ["Page one text.", "Page two text."])
    with patch("app.loaders.pdf_loader.fitz.open", return_value=mock_doc):
        doc = PdfLoader().load(f)

    assert len(doc.chunks) == 2
    assert doc.chunks[0].page == 1
    assert doc.chunks[1].page == 2
    assert "Page one" in doc.raw_text


def test_load_uses_pdf_title_from_metadata(tmp_path: Path) -> None:
    f, mock_doc = _loader_with_mock_doc(tmp_path, ["content"], {"title": "My Manual", "author": "Bob"})
    with patch("app.loaders.pdf_loader.fitz.open", return_value=mock_doc):
        doc = PdfLoader().load(f)

    assert doc.metadata.title == "My Manual"
    assert doc.metadata.author == "Bob"
    assert doc.metadata.format == DocumentFormat.PDF


def test_load_falls_back_to_stem_when_no_title(tmp_path: Path) -> None:
    f, mock_doc = _loader_with_mock_doc(tmp_path, ["text"], {"title": "", "author": ""})
    with patch("app.loaders.pdf_loader.fitz.open", return_value=mock_doc):
        doc = PdfLoader().load(f)

    assert doc.metadata.title == f.stem


def test_load_skips_blank_pages(tmp_path: Path) -> None:
    f, mock_doc = _loader_with_mock_doc(tmp_path, ["real text", "   ", "more text"])
    with patch("app.loaders.pdf_loader.fitz.open", return_value=mock_doc):
        doc = PdfLoader().load(f)

    assert len(doc.chunks) == 2  # blank page excluded


def test_load_page_count_from_fitz(tmp_path: Path) -> None:
    f, mock_doc = _loader_with_mock_doc(tmp_path, ["p1", "p2", "p3"])
    with patch("app.loaders.pdf_loader.fitz.open", return_value=mock_doc):
        doc = PdfLoader().load(f)

    assert doc.metadata.page_count == 3


# ---------------------------------------------------------------------------
# load — error paths
# ---------------------------------------------------------------------------


def test_load_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        PdfLoader().load(tmp_path / "missing.pdf")


def test_load_raises_value_error_on_corrupt_pdf(tmp_path: Path) -> None:
    f = tmp_path / "bad.pdf"
    f.write_bytes(b"not a pdf")
    with patch("app.loaders.pdf_loader.fitz.open", side_effect=Exception("bad format")):
        with pytest.raises(ValueError, match="Cannot open PDF"):
            PdfLoader().load(f)
