from pathlib import Path

from app.embeddings.ollama_embedder import EmbedderProtocol, OllamaEmbedder
from app.indexing.chunker import chunk_document
from app.loaders.registry import SUPPORTED_EXTENSIONS, load_document
from app.services.vector_store import VectorStore
from app.utils.logger import logger


class DocumentIndexer:
    """Orchestrates the full pipeline: load → chunk → embed → store."""

    def __init__(
        self,
        embedder: EmbedderProtocol | None = None,
        store: VectorStore | None = None,
    ) -> None:
        self._embedder = embedder or OllamaEmbedder()
        self._store = store or VectorStore()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def index_file(self, path: Path, force: bool = False) -> int:
        """Index a single file. Returns the number of chunks stored.

        Args:
            path:  Absolute path to the document.
            force: Re-index even if the file was already indexed.
        """
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if not force and self._store.file_exists(str(path)):
            logger.info(f"Already indexed, skipping: {path.name}")
            return 0

        logger.info(f"Indexing: {path.name}")

        doc = load_document(path)
        chunks = chunk_document(doc)

        if not chunks:
            logger.warning(f"No text chunks extracted from: {path.name}")
            return 0

        # Remove stale chunks before re-indexing (force=True path).
        if force:
            removed = self._store.delete_by_file(str(path))
            if removed:
                logger.debug(f"Removed {removed} stale chunks for: {path.name}")

        texts = [c.text for c in chunks]
        embeddings = self._embedder.embed_batch(texts)

        self._store.upsert(
            ids=[c.id for c in chunks],
            embeddings=embeddings,
            documents=texts,
            metadatas=[
                {
                    "file_path": c.file_path,
                    "file_name": c.file_name,
                    "page": c.page,
                    "title": c.title,
                    "format": c.format,
                    "chunk_index": c.chunk_index,
                }
                for c in chunks
            ],
        )

        logger.info(f"Indexed {len(chunks)} chunks ← {path.name}")
        return len(chunks)

    def index_directory(self, directory: Path, force: bool = False) -> dict:
        """Recursively index all supported files in a directory.

        Returns a summary dict: {indexed, skipped, failed, files}.
        """
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        summary: dict = {"indexed": 0, "skipped": 0, "failed": 0, "files": []}

        paths = sorted(
            p for p in directory.rglob("*")
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        logger.info(f"Found {len(paths)} supported files in: {directory}")

        for path in paths:
            try:
                count = self.index_file(path, force=force)
                if count > 0:
                    summary["indexed"] += 1
                    summary["files"].append(str(path))
                else:
                    summary["skipped"] += 1
            except Exception as exc:
                logger.error(f"Failed to index '{path.name}': {exc}")
                summary["failed"] += 1

        logger.info(
            f"Indexing complete — indexed: {summary['indexed']}, "
            f"skipped: {summary['skipped']}, failed: {summary['failed']}"
        )
        return summary

    def remove_file(self, path: Path) -> int:
        """Remove all chunks belonging to a file. Returns count removed."""
        removed = self._store.delete_by_file(str(path))
        logger.info(f"Removed {removed} chunks for: {path.name}")
        return removed

    def stats(self) -> dict:
        """Return basic statistics about the current index."""
        return {"total_chunks": self._store.count()}
