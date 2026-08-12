"""Ollama LLM client — generate and stream answers from a local model."""
import json
from collections.abc import Iterator
from typing import Protocol

import httpx

from app.config.settings import settings
from app.utils.logger import logger


def _build_timeout() -> httpx.Timeout:
    return httpx.Timeout(
        connect=settings.llm_timeout_connect,
        read=settings.llm_timeout_read,
        write=settings.llm_timeout_write,
        pool=5.0,
    )


class LLMClientProtocol(Protocol):
    """Structural interface for any LLM backend."""

    def generate(self, prompt: str) -> str: ...
    def generate_stream(self, prompt: str) -> Iterator[str]: ...


class OllamaLLMClient:
    """Call Ollama's /api/generate endpoint for text completion."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        base = base_url or settings.ollama_base_url
        self._generate_url = f"{base}/api/generate"
        self._model = model or settings.ollama_llm_model

    def generate(self, prompt: str) -> str:
        """Return the full response text (non-streaming)."""
        logger.debug(f"LLM generate — model={self._model}, prompt_len={len(prompt)}")
        try:
            response = httpx.post(
                self._generate_url,
                json={"model": self._model, "prompt": prompt, "stream": False},
                timeout=_build_timeout(),
            )
            response.raise_for_status()
            return response.json()["response"]
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama LLM request failed [{exc.response.status_code}]: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(
                f"Cannot reach Ollama at {self._generate_url}. Is 'ollama serve' running? ({exc})"
            ) from exc

    def generate_stream(self, prompt: str) -> Iterator[str]:
        """Yield response tokens as they arrive (streaming)."""
        logger.debug(f"LLM stream — model={self._model}, prompt_len={len(prompt)}")
        try:
            with httpx.stream(
                "POST",
                self._generate_url,
                json={"model": self._model, "prompt": prompt, "stream": True},
                timeout=_build_timeout(),
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line)
                    token = chunk.get("response", "")
                    if token:
                        yield token
                    if chunk.get("done"):
                        break
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama LLM stream failed [{exc.response.status_code}]: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise RuntimeError(
                f"Cannot reach Ollama at {self._generate_url}. Is 'ollama serve' running? ({exc})"
            ) from exc
