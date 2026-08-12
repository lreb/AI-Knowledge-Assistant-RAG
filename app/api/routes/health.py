"""Health check endpoint — verifies Ollama reachability."""
import httpx
from fastapi import APIRouter

from app.api.models import HealthResponse
from app.config.settings import settings

router = APIRouter()

_OLLAMA_PROBE_TIMEOUT = 3.0


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Return service status and Ollama connectivity."""
    try:
        resp = httpx.get(
            f"{settings.ollama_base_url}/api/tags",
            timeout=_OLLAMA_PROBE_TIMEOUT,
        )
        ollama_ok = resp.status_code == 200
    except Exception:
        ollama_ok = False

    return HealthResponse(
        status="ok" if ollama_ok else "degraded",
        ollama_reachable=ollama_ok,
        model=settings.ollama_llm_model,
    )
