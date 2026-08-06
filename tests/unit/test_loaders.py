import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.loaders.registry import SUPPORTED_EXTENSIONS, load_document
from app.loaders.text_loader import TextLoader
from app.models.document import DocumentFormat


def test_supported_extensions_covers_common_formats() -> None:
    for ext in {".pdf", ".docx", ".txt", ".md", ".html", ".json"}:
        assert ext in SUPPORTED_EXTENSIONS


# ---------------------------------------------------------------------------
# TextLoader — TXT
# ---------------------------------------------------------------------------


def test_txt_loader(tmp_path: Path) -> None:
    f = tmp_path / "notes.txt"
    f.write_text("Hello world\nLine 2", encoding="utf-8")

    doc = load_document(f)

    assert doc.metadata.format == DocumentFormat.TXT
    assert doc.metadata.file_name == "notes.txt"
    assert "Hello world" in doc.raw_text
    assert len(doc.chunks) == 1
    assert doc.chunks[0].page == 1


# ---------------------------------------------------------------------------
# TextLoader — Markdown
# ---------------------------------------------------------------------------


def test_markdown_loader(tmp_path: Path) -> None:
    f = tmp_path / "README.md"
    f.write_text("# Title\n\nSome content here.", encoding="utf-8")

    doc = load_document(f)

    assert doc.metadata.format == DocumentFormat.MARKDOWN
    assert "Title" in doc.raw_text


# ---------------------------------------------------------------------------
# TextLoader — HTML
# ---------------------------------------------------------------------------


def test_html_loader_strips_tags(tmp_path: Path) -> None:
    f = tmp_path / "page.html"
    f.write_text(
        "<html><body><h1>Title</h1><p>Content paragraph.</p></body></html>",
        encoding="utf-8",
    )

    doc = load_document(f)

    assert doc.metadata.format == DocumentFormat.HTML
    assert "Title" in doc.raw_text
    assert "Content paragraph" in doc.raw_text
    assert "<h1>" not in doc.raw_text


# ---------------------------------------------------------------------------
# TextLoader — JSON
# ---------------------------------------------------------------------------


def test_json_loader(tmp_path: Path) -> None:
    payload = {"key": "value", "items": [1, 2, 3]}
    f = tmp_path / "data.json"
    f.write_text(json.dumps(payload), encoding="utf-8")

    doc = load_document(f)

    assert doc.metadata.format == DocumentFormat.JSON
    assert "value" in doc.raw_text


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------


def test_metadata_fields(tmp_path: Path) -> None:
    f = tmp_path / "manual.txt"
    f.write_text("content", encoding="utf-8")

    doc = load_document(f)

    assert doc.metadata.file_path == str(f)
    assert doc.metadata.size_bytes > 0
    assert doc.metadata.title == "manual"


def test_text_loader_raises_file_not_found_directly() -> None:
    """TextLoader.load raises its own FileNotFoundError before the registry check."""
    with pytest.raises(FileNotFoundError):
        TextLoader().load(Path("/nonexistent/missing.txt"))


def test_text_loader_raises_value_error_on_os_error(tmp_path: Path) -> None:
    f = tmp_path / "locked.txt"
    f.write_text("content", encoding="utf-8")
    with patch.object(Path, "read_text", side_effect=OSError("permission denied")):
        with pytest.raises(ValueError, match="Cannot read"):
            TextLoader().load(f)



    f = tmp_path / "page.htm"
    f.write_text("<p>Hello</p>", encoding="utf-8")
    doc = load_document(f)
    assert doc.metadata.format == DocumentFormat.HTML


def test_invalid_json_falls_back_to_raw(tmp_path: Path) -> None:
    f = tmp_path / "broken.json"
    f.write_text("{ not valid json ", encoding="utf-8")
    doc = load_document(f)
    assert "not valid" in doc.raw_text


def test_registry_reraises_loader_exception(tmp_path: Path) -> None:
    """When a matched loader raises, registry logs and re-raises the same exception."""
    f = tmp_path / "corrupt.txt"
    f.write_text("data", encoding="utf-8")
    loader = MagicMock()
    loader.can_load.return_value = True
    loader.load.side_effect = ValueError("parse error")
    with patch("app.loaders.registry._LOADERS", new=[loader]):
        with pytest.raises(ValueError, match="parse error"):
            load_document(f)





def test_file_not_found_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_document(Path("/nonexistent/file.txt"))


def test_unsupported_extension_raises(tmp_path: Path) -> None:
    f = tmp_path / "archive.xyz"
    f.write_text("data")

    with pytest.raises(ValueError, match="Unsupported"):
        load_document(f)
