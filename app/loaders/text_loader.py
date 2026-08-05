import json
from pathlib import Path

from app.loaders.base import BaseLoader
from app.models.document import DocumentChunk, DocumentFormat, DocumentMetadata, LoadedDocument
from app.utils.logger import logger

_EXT_FORMAT: dict[str, DocumentFormat] = {
    ".txt": DocumentFormat.TXT,
    ".md": DocumentFormat.MARKDOWN,
    ".markdown": DocumentFormat.MARKDOWN,
    ".html": DocumentFormat.HTML,
    ".htm": DocumentFormat.HTML,
    ".json": DocumentFormat.JSON,
}


def _strip_html(raw: str) -> str:
    from bs4 import BeautifulSoup

    return BeautifulSoup(raw, "html.parser").get_text(separator="\n")


def _flatten_json(raw: str) -> str:
    """Convert JSON to indented text so the LLM can read it."""
    try:
        data = json.loads(raw)
        return json.dumps(data, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        return raw


class TextLoader(BaseLoader):
    SUPPORTED = set(_EXT_FORMAT.keys())

    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() in self.SUPPORTED

    def load(self, path: Path) -> LoadedDocument:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        ext = path.suffix.lower()
        fmt = _EXT_FORMAT[ext]

        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise ValueError(f"Cannot read '{path.name}': {exc}") from exc

        if fmt == DocumentFormat.HTML:
            text = _strip_html(raw)
        elif fmt == DocumentFormat.JSON:
            text = _flatten_json(raw)
        else:
            text = raw

        metadata = DocumentMetadata(
            file_path=str(path),
            file_name=path.name,
            format=fmt,
            size_bytes=path.stat().st_size,
            page_count=1,
            title=path.stem,
        )

        chunk = DocumentChunk(text=text, page=1, metadata=metadata, chunk_index=0)

        logger.info(f"Text loaded: {path.name} (format={fmt.value})")
        return LoadedDocument(metadata=metadata, chunks=[chunk], raw_text=text)
