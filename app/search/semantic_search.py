"""Semantic search engine — embeds a query and retrieves ranked chunks."""
import time

from app.config.settings import settings
from app.embeddings.ollama_embedder import EmbedderProtocol, OllamaEmbedder
from app.search.models import SearchQuery, SearchResponse
from app.services.vector_store import SearchResult, VectorStore
from app.utils.logger import logger


def _to_chroma_where(filters: dict | None) -> dict | None:
    """Normalize user filters into a valid ChromaDB where-clause.

    Chroma accepts either a single field mapping (e.g. {"file_name": "x.pdf"})
    or a logical operator object. If multiple plain key/value filters are provided,
    convert them into an explicit $and expression.
    """
    if not filters:
        return None
    if len(filters) == 1:
        return filters
    return {"$and": [{k: v} for k, v in filters.items()]}


class SemanticSearchEngine:
    """Convert a natural-language query into an embedding, search ChromaDB,
    and return ranked, threshold-filtered results."""

    def __init__(
        self,
        embedder: EmbedderProtocol | None = None,
        store: VectorStore | None = None,
    ) -> None:
        self._embedder = embedder or OllamaEmbedder()
        self._store = store or VectorStore()

    # ------------------------------------------------------------------
    # Primary API
    # ------------------------------------------------------------------

    def search(self, query: SearchQuery) -> SearchResponse:
        """Execute a semantic search and return a :class:`SearchResponse`.

        Raises:
            ValueError: if *query.query* is blank.
        """
        if not query.query or not query.query.strip():
            raise ValueError("Search query must not be empty.")

        top_k = query.top_k or settings.top_k
        start = time.perf_counter()

        logger.info(f"Semantic search: '{query.query}' (top_k={top_k})")

        embedding = self._embedder.embed(query.query.strip())
        raw_results: list[SearchResult] = self._store.query(
            query_embedding=embedding,
            n_results=top_k,
            where=_to_chroma_where(query.filters),
        )

        # Apply minimum-similarity threshold.
        filtered = [r for r in raw_results if r.score >= query.score_threshold]

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            f"Search completed in {elapsed_ms} ms — "
            f"{len(filtered)} results (threshold={query.score_threshold})"
        )

        return SearchResponse(
            query=query.query,
            results=filtered,
            total_found=len(filtered),
            search_time_ms=elapsed_ms,
        )

    def search_text(
        self,
        text: str,
        top_k: int | None = None,
        score_threshold: float = 0.0,
        filters: dict | None = None,
    ) -> SearchResponse:
        """Convenience wrapper — build a :class:`SearchQuery` and call :meth:`search`."""
        return self.search(
            SearchQuery(
                query=text,
                top_k=top_k or settings.top_k,
                score_threshold=score_threshold,
                filters=filters or {},
            )
        )
