"""Semantic search endpoint — query the vector store without LLM generation."""
from fastapi import APIRouter, HTTPException

from app.api.models import SearchApiResponse, SearchRequest, SearchResultItem
from app.search.models import SearchQuery
from app.search.semantic_search import SemanticSearchEngine
from app.utils.logger import logger

router = APIRouter()


@router.post("/search", response_model=SearchApiResponse, tags=["Search"])
def search(request: SearchRequest) -> SearchApiResponse:
    """Embed the query and return the top-K most similar document chunks."""
    logger.info(f"POST /search — query='{request.query[:80]}'")
    try:
        engine = SemanticSearchEngine()
        response = engine.search(
            SearchQuery(
                query=request.query,
                top_k=request.top_k,
                score_threshold=request.score_threshold,
                filters=request.filters or {},
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return SearchApiResponse(
        query=response.query,
        results=[
            SearchResultItem(
                text=r.text,
                score=r.score,
                file_name=r.file_name,
                file_path=r.file_path,
                page=r.page,
                chunk_index=r.chunk_index,
            )
            for r in response.results
        ],
        total_found=response.total_found,
        search_time_ms=response.search_time_ms,
    )
