from dataclasses import dataclass

import chromadb
from chromadb import Collection

from app.config.settings import settings
from app.utils.logger import logger


@dataclass
class SearchResult:
    text: str
    score: float          # cosine similarity (0–1, higher is better)
    file_path: str
    file_name: str
    page: int
    title: str
    chunk_index: int


class VectorStore:
    """Thin wrapper around a ChromaDB persistent collection."""

    def __init__(
        self,
        persist_dir: str | None = None,
        collection_name: str | None = None,
    ) -> None:
        self._client = chromadb.PersistentClient(
            path=persist_dir or settings.chroma_persist_dir,
        )
        self._collection: Collection = self._client.get_or_create_collection(
            name=collection_name or settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.debug(
            f"VectorStore ready — collection '{self._collection.name}' "
            f"({self._collection.count()} chunks)"
        )

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        """Insert or update chunks. Existing IDs are overwritten."""
        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.debug(f"Upserted {len(ids)} chunks into '{self._collection.name}'")

    def delete_by_file(self, file_path: str) -> int:
        """Remove all chunks that belong to a given file. Returns the count deleted."""
        existing = self._collection.get(
            where={"file_path": file_path},
            include=[],
        )
        ids = existing["ids"]
        if ids:
            self._collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} chunks for: {file_path}")
        return len(ids)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def query(
        self,
        query_embedding: list[float],
        n_results: int | None = None,
        where: dict | None = None,
    ) -> list[SearchResult]:
        """Return the top-K most similar chunks for a given embedding."""
        n_results = n_results or settings.top_k
        raw = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        results: list[SearchResult] = []
        for doc, meta, dist in zip(
            raw["documents"][0],
            raw["metadatas"][0],
            raw["distances"][0],
        ):
            # ChromaDB cosine distance is in [0, 2]; convert to similarity [0, 1].
            similarity = 1.0 - dist / 2.0
            results.append(
                SearchResult(
                    text=doc,
                    score=round(similarity, 4),
                    file_path=meta.get("file_path", ""),
                    file_name=meta.get("file_name", ""),
                    page=int(meta.get("page", 0)),
                    title=meta.get("title", ""),
                    chunk_index=int(meta.get("chunk_index", 0)),
                )
            )
        return results

    def file_exists(self, file_path: str) -> bool:
        """Return True if at least one chunk from this file is already stored."""
        result = self._collection.get(
            where={"file_path": file_path},
            limit=1,
            include=[],
        )
        return len(result["ids"]) > 0

    def count(self) -> int:
        """Total number of chunks in the collection."""
        return self._collection.count()
