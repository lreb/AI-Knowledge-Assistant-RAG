import hashlib
from dataclasses import dataclass

from app.config.settings import settings
from app.models.document import LoadedDocument


@dataclass
class IndexableChunk:
    """A text chunk ready for embedding and storage."""

    id: str
    text: str
    chunk_index: int
    file_path: str
    file_name: str
    page: int
    title: str
    format: str


def _make_id(file_path: str, chunk_index: int) -> str:
    """Deterministic ID — same file + index always produces the same ID (enables upserts)."""
    key = f"{file_path}:{chunk_index}"
    return hashlib.sha256(key.encode()).hexdigest()[:32]


def _split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Sliding-window character split that respects natural word boundaries."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        if end >= len(text):
            chunks.append(text[start:].strip())
            break

        # Prefer splitting at a paragraph boundary, then a word boundary.
        split_at = text.rfind("\n", start, end)
        if split_at <= start:
            split_at = text.rfind(" ", start, end)
        if split_at <= start:
            split_at = end

        chunk = text[start:split_at].strip()
        if chunk:
            chunks.append(chunk)

        # Move start forward by (chunk_size - overlap) but never backwards.
        step = max(1, split_at - start - overlap)
        start += step

    return chunks


def chunk_document(
    doc: LoadedDocument,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[IndexableChunk]:
    """Split every page of a LoadedDocument into overlapping IndexableChunks."""
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    result: list[IndexableChunk] = []
    global_index = 0

    for doc_chunk in doc.chunks:
        for text in _split_text(doc_chunk.text, chunk_size, overlap):
            result.append(
                IndexableChunk(
                    id=_make_id(doc.metadata.file_path, global_index),
                    text=text,
                    chunk_index=global_index,
                    file_path=doc.metadata.file_path,
                    file_name=doc.metadata.file_name,
                    page=doc_chunk.page,
                    title=doc.metadata.title,
                    format=doc.metadata.format.value,
                )
            )
            global_index += 1

    return result
