"""FastAPI application — entry point for the AI Knowledge Assistant REST API."""
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI

from app.api.routes import ask, health, index, search
from app.config.settings import settings
from app.utils.logger import logger

_API_PREFIX = "/api/v1"


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:  # noqa: ARG001
    logger.info(f"Starting {settings.app_name} API — model={settings.ollama_llm_model}")
    yield
    logger.info("API shutdown complete.")


app = FastAPI(
    title=settings.app_name,
    description="Local-first AI Knowledge Assistant — RAG + Semantic Search REST API",
    version="0.6.0",
    lifespan=_lifespan,
)

app.include_router(health.router)
app.include_router(ask.router, prefix=_API_PREFIX)
app.include_router(search.router, prefix=_API_PREFIX)
app.include_router(index.router, prefix=_API_PREFIX)
