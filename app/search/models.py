"""Search request and response models for the retrieval layer."""
from dataclasses import dataclass, field

from app.services.vector_store import SearchResult

FilterValue = str | int | float | bool


@dataclass
class SearchQuery:
    """Parameters for a semantic search request."""

    query: str
    top_k: int = 5
    # Minimum cosine similarity [0–1]. Results below this are dropped.
    score_threshold: float = 0.0
    # Optional ChromaDB `where` filter (e.g. {"file_name": "manual.pdf"}).
    filters: dict[str, FilterValue] = field(default_factory=dict)


@dataclass
class SearchResponse:
    """Results returned by the semantic search engine."""

    query: str
    results: list[SearchResult]
    total_found: int
    search_time_ms: float
