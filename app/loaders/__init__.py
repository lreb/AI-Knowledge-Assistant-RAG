"""Document loaders (PDF, DOCX, Markdown, TXT, HTML, JSON)."""

from app.loaders.registry import SUPPORTED_EXTENSIONS, load_document

__all__ = ["load_document", "SUPPORTED_EXTENSIONS"]
