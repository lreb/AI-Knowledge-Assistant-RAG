from pathlib import Path

import fitz  # PyMuPDF

from app.loaders.base import BaseLoader
from app.models.document import DocumentChunk, DocumentFormat, DocumentMetadata, LoadedDocument
from app.utils.logger import logger


class PdfLoader(BaseLoader):
    SUPPORTED = {".pdf"}

    def can_load(self, path: Path) -> bool:
        return path.suffix.lower() in self.SUPPORTED

    def load(self, path: Path) -> LoadedDocument:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        try:
            doc = fitz.open(str(path))
        except Exception as exc:
            raise ValueError(f"Cannot open PDF '{path.name}': {exc}") from exc

        raw_meta = doc.metadata or {}
        metadata = DocumentMetadata(
            file_path=str(path),
            file_name=path.name,
            format=DocumentFormat.PDF,
            size_bytes=path.stat().st_size,
            page_count=len(doc),
            title=raw_meta.get("title") or path.stem,
            author=raw_meta.get("author") or "",
            extra={k: v for k, v in raw_meta.items() if v},
        )

        chunks: list[DocumentChunk] = []
        raw_parts: list[str] = []

        for page_num, page in enumerate(doc, start=1):
            text = page.get_text()
            if not text.strip():
                logger.debug(f"{path.name} — page {page_num} has no text (may be scanned)")
                continue
            raw_parts.append(text)
            chunks.append(
                DocumentChunk(
                    text=text,
                    page=page_num,
                    metadata=metadata,
                    chunk_index=page_num - 1,
                )
            )

        doc.close()

        logger.info(f"PDF loaded: {path.name} ({metadata.page_count} pages, {len(chunks)} text pages)")
        return LoadedDocument(
            metadata=metadata,
            chunks=chunks,
            raw_text="\n".join(raw_parts),
        )
