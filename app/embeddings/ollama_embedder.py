from typing import Protocol

import httpx

from app.config.settings import settings
from app.utils.logger import logger

# Ollama /api/embeddings timeout — large documents can be slow on CPU.
_TIMEOUT = httpx.Timeout(connect=5.0, read=120.0, write=30.0, pool=5.0)


class EmbedderProtocol(Protocol):
    """Structural interface — any callable embedder must satisfy this."""

    def embed(self, text: str) -> list[float]: ...
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...


class OllamaEmbedder:
    """Generate embeddings via Ollama's REST API (nomic-embed-text by default)."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        self._url = f"{base_url or settings.ollama_base_url}/api/embeddings"
        self._model = model or settings.ollama_embed_model

    def embed(self, text: str) -> list[float]:
        """Return the embedding vector for a single text string."""
        try:
            response = httpx.post(
                self._url,
                json={"model": self._model, "prompt": text},
                timeout=_TIMEOUT,
            )
            response.raise_for_status()
            return response.json()["embedding"]
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama embedding request failed [{exc.response.status_code}]: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(
                f"Cannot reach Ollama at {self._url}. Is 'ollama serve' running? ({exc})"
            ) from exc

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Return embeddings for a list of texts (sequential — Ollama has no batch endpoint)."""
        embeddings = []
        for i, text in enumerate(texts):
            logger.debug(f"Embedding chunk {i + 1}/{len(texts)}")
            embeddings.append(self.embed(text))
        return embeddings
