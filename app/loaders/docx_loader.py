from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

from app.loaders.base import BaseLoader
from app.models.document import DocumentChunk, DocumentFormat, DocumentMetadata, LoadedDocument
from app.utils.logger import logger


def _extract_author(doc: Document) -> str:
    try:
        return doc.core_properties.author or ""
    except Exception:
        return ""


def _extract_title(doc: Document, fallback: str) -> str:
    try:
        return doc.core_properties.title or fallback
    except Exception:
        return fallback


def _paragraph_text(doc: Document) -> list[str]:
    return [p.text for p in doc.paragraphs if p.text.strip()]


def _table_text(doc: Document) -> list[str]:
    """Extract text from all table cells."""
    rows: list[str] = []
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                rows.append(" | ".join(cells))
    return rows


class DocxLoader(BaseLoader):
    SUPPORTED = {".docx"}

    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() in self.SUPPORTED

    def load(self, path: Path) -> LoadedDocument:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        try:
            doc = Document(str(path))
        except Exception as exc:
            raise ValueError(f"Cannot open DOCX '{path.name}': {exc}") from exc

        paragraphs = _paragraph_text(doc)
        tables = _table_text(doc)
        raw_text = "\n".join(paragraphs + tables)

        metadata = DocumentMetadata(
            file_path=str(path),
            file_name=path.name,
            format=DocumentFormat.DOCX,
            size_bytes=path.stat().st_size,
            page_count=1,
            title=_extract_title(doc, path.stem),
            author=_extract_author(doc),
        )

        chunk = DocumentChunk(text=raw_text, page=1, metadata=metadata, chunk_index=0)

        logger.info(f"DOCX loaded: {path.name} ({len(paragraphs)} paragraphs)")
        return LoadedDocument(metadata=metadata, chunks=[chunk], raw_text=raw_text)
