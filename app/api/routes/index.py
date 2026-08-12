"""Document indexing endpoint — trigger ingestion of a local directory."""
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.api.models import IndexRequest, IndexResponse
from app.config.settings import settings
from app.indexing.indexer import DocumentIndexer
from app.utils.logger import logger

router = APIRouter()


@router.post("/index", response_model=IndexResponse, tags=["Indexing"])
def index_documents(request: IndexRequest | None = None) -> IndexResponse:
    """Index all supported documents in the given directory (defaults to KNOWLEDGE_DIR)."""
    target = Path(
        request.directory if request and request.directory else settings.knowledge_dir
    )
    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Directory not found: {target}")

    logger.info(f"POST /index — directory='{target}'")
    start = time.perf_counter()
    try:
        summary = DocumentIndexer().index_directory(target)
    except Exception as exc:
        logger.error(f"Indexing failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    return IndexResponse(
        indexed=summary["indexed"],
        failed=summary["failed"],
        skipped=summary["skipped"],
        elapsed_ms=elapsed_ms,
    )
