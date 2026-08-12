"""Ask endpoints — non-streaming and SSE streaming RAG answers."""
import json
from collections.abc import Generator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.api.models import AskRequest, AskResponse, SourceResponse
from app.config.settings import settings
from app.rag.pipeline import RAGPipeline
from app.utils.logger import logger

router = APIRouter()


def _build_pipeline(request: AskRequest) -> RAGPipeline:
    return RAGPipeline(
        top_k=request.top_k or settings.top_k,
        score_threshold=request.score_threshold,
    )


@router.post("/ask", response_model=AskResponse, tags=["RAG"])
def ask(request: AskRequest) -> AskResponse:
    """Retrieve context and generate a complete answer in one response."""
    logger.info(f"POST /ask — question='{request.question[:80]}'")
    try:
        result = _build_pipeline(request).answer(request.question, filters=request.filters)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return AskResponse(
        question=result.question,
        answer=result.answer,
        sources=[
            SourceResponse(
                file_name=s.file_name,
                file_path=s.file_path,
                page=s.page,
                score=s.score,
            )
            for s in result.sources
        ],
        elapsed_ms=result.elapsed_ms,
        top_k_used=result.top_k_used,
    )


@router.post("/ask/stream", tags=["RAG"])
def ask_stream(request: AskRequest) -> StreamingResponse:
    """Stream answer tokens via Server-Sent Events, then emit sources on completion.

    Each SSE event is a JSON object:
    - ``{"token": "<text>"}``  — incremental token
    - ``{"done": true, "sources": [...]}`` — final event with source list
    """
    logger.info(f"POST /ask/stream — question='{request.question[:80]}'")
    try:
        pipeline = _build_pipeline(request)
        token_iter, chunks = pipeline.answer_stream(request.question, filters=request.filters)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    def _generate() -> Generator[str, None, None]:
        try:
            for token in token_iter:
                yield f"data: {json.dumps({'token': token})}\n\n"
        except RuntimeError as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"
            return

        sources = RAGPipeline._deduplicated_sources(chunks)
        payload = [
            {
                "file_name": s.file_name,
                "file_path": s.file_path,
                "page": s.page,
                "score": s.score,
            }
            for s in sources
        ]
        yield f"data: {json.dumps({'done': True, 'sources': payload})}\n\n"

    return StreamingResponse(_generate(), media_type="text/event-stream")
