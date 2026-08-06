"""Tests for DocxLoader — python-docx is fully mocked."""
from pathlib import Path
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from app.loaders.docx_loader import (
    DocxLoader,
    _extract_author,
    _extract_title,
    _paragraph_text,
    _table_text,
)
from app.models.document import DocumentFormat


def _make_docx_doc(
    paragraphs: list[str] | None = None,
    tables: list[list[list[str]]] | None = None,
    title: str = "Doc Title",
    author: str = "Doc Author",
) -> MagicMock:
    doc = MagicMock()
    doc.core_properties.title = title
    doc.core_properties.author = author

    para_mocks = []
    for text in (paragraphs or []):
        p = MagicMock()
        p.text = text
        para_mocks.append(p)
    doc.paragraphs = para_mocks

    table_mocks = []
    for table_data in (tables or []):
        table = MagicMock()
        row_mocks = []
        for row_data in table_data:
            row = MagicMock()
            cell_mocks = []
            for cell_text in row_data:
                cell = MagicMock()
                cell.text = cell_text
                cell_mocks.append(cell)
            row.cells = cell_mocks
            row_mocks.append(row)
        table.rows = row_mocks
        table_mocks.append(table)
    doc.tables = table_mocks

    return doc


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def test_extract_author_returns_value() -> None:
    doc = MagicMock()
    doc.core_properties.author = "Alice"
    assert _extract_author(doc) == "Alice"


def test_extract_author_returns_empty_on_exception() -> None:
    doc = MagicMock()
    type(doc.core_properties).author = PropertyMock(side_effect=Exception("oops"))
    assert _extract_author(doc) == ""


def test_extract_title_returns_value() -> None:
    doc = MagicMock()
    doc.core_properties.title = "My Title"
    assert _extract_title(doc, "fallback") == "My Title"


def test_extract_title_returns_fallback_when_empty() -> None:
    doc = MagicMock()
    doc.core_properties.title = ""
    assert _extract_title(doc, "fallback") == "fallback"


def test_extract_title_returns_fallback_on_exception() -> None:
    doc = MagicMock()
    type(doc.core_properties).title = PropertyMock(side_effect=Exception("oops"))
    assert _extract_title(doc, "fallback") == "fallback"


def test_paragraph_text_filters_blank() -> None:
    doc = _make_docx_doc(paragraphs=["Hello", "", "  ", "World"])
    result = _paragraph_text(doc)
    assert result == ["Hello", "World"]


def test_table_text_joins_cells() -> None:
    doc = _make_docx_doc(tables=[[["Col A", "Col B"], ["", "only B"]]])
    rows = _table_text(doc)
    assert rows[0] == "Col A | Col B"
    assert rows[1] == "only B"


def test_table_text_skips_empty_rows() -> None:
    doc = _make_docx_doc(tables=[[["", "  "]]])
    assert _table_text(doc) == []


# ---------------------------------------------------------------------------
# can_load
# ---------------------------------------------------------------------------


def test_can_load_docx(tmp_path: Path) -> None:
    loader = DocxLoader()
    assert loader.can_load(tmp_path / "file.docx")
    assert not loader.can_load(tmp_path / "file.pdf")


# ---------------------------------------------------------------------------
# load — happy paths
# ---------------------------------------------------------------------------


def test_load_extracts_paragraphs(tmp_path: Path) -> None:
    f = tmp_path / "report.docx"
    f.write_bytes(b"fake docx content")
    mock_doc = _make_docx_doc(paragraphs=["Section one.", "Section two."])

    with patch("app.loaders.docx_loader.Document", return_value=mock_doc):
        doc = DocxLoader().load(f)

    assert "Section one." in doc.raw_text
    assert doc.metadata.format == DocumentFormat.DOCX
    assert doc.metadata.file_name == "report.docx"


def test_load_includes_table_text(tmp_path: Path) -> None:
    f = tmp_path / "data.docx"
    f.write_bytes(b"fake")
    mock_doc = _make_docx_doc(
        paragraphs=["Intro."],
        tables=[[["Col A", "Col B"]]],
    )

    with patch("app.loaders.docx_loader.Document", return_value=mock_doc):
        doc = DocxLoader().load(f)

    assert "Col A" in doc.raw_text


def test_load_metadata_from_core_properties(tmp_path: Path) -> None:
    f = tmp_path / "manual.docx"
    f.write_bytes(b"fake")
    mock_doc = _make_docx_doc(title="Service Manual", author="Toyota")

    with patch("app.loaders.docx_loader.Document", return_value=mock_doc):
        doc = DocxLoader().load(f)

    assert doc.metadata.title == "Service Manual"
    assert doc.metadata.author == "Toyota"


# ---------------------------------------------------------------------------
# load — error paths
# ---------------------------------------------------------------------------


def test_load_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        DocxLoader().load(tmp_path / "missing.docx")


def test_load_raises_value_error_on_corrupt(tmp_path: Path) -> None:
    f = tmp_path / "bad.docx"
    f.write_bytes(b"not a zip")
    with patch("app.loaders.docx_loader.Document", side_effect=Exception("bad zip")):
        with pytest.raises(ValueError, match="Cannot open DOCX"):
            DocxLoader().load(f)
