"""RAG pipeline — retrieves context then generates an answer with source citations."""
import time
from collections.abc import Iterator
from dataclasses import dataclass, field

from app.config.settings import settings
from app.prompts.rag_prompt import RAGPromptBuilder
from app.rag.llm_client import LLMClientProtocol, OllamaLLMClient
from app.search.semantic_search import SemanticSearchEngine
from app.services.vector_store import SearchResult
from app.utils.logger import logger


@dataclass
class CitedSource:
    file_name: str
    file_path: str
    page: int
    score: float


@dataclass
class RAGResponse:
    question: str
    answer: str
    sources: list[CitedSource]
    context_chunks: list[SearchResult]
    elapsed_ms: float
    top_k_used: int = field(default=0)


class RAGPipeline:
    """End-to-end: question → retrieve → prompt → LLM → RAGResponse."""

    def __init__(
        self,
        search_engine: SemanticSearchEngine | None = None,
        llm_client: LLMClientProtocol | None = None,
        prompt_builder: RAGPromptBuilder | None = None,
        top_k: int | None = None,
        score_threshold: float = 0.0,
    ) -> None:
        self._search = search_engine or SemanticSearchEngine()
        self._llm = llm_client or OllamaLLMClient()
        self._prompt = prompt_builder or RAGPromptBuilder()
        self._top_k = top_k or settings.top_k
        self._score_threshold = score_threshold

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def answer(self, question: str, filters: dict | None = None) -> RAGResponse:
        """Retrieve context, build a prompt, call the LLM, return a RAGResponse."""
        if not question or not question.strip():
            raise ValueError("Question must not be empty.")

        start = time.perf_counter()
        question = question.strip()

        logger.info(f"RAG query: '{question}'")

        chunks = self._retrieve(question, filters)
        prompt = self._prompt.build(question, chunks)

        logger.debug(f"Sending prompt to LLM ({len(prompt)} chars, {len(chunks)} chunks)")
        raw_answer = self._llm.generate(prompt)

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        sources = self._deduplicated_sources(chunks)

        logger.info(
            f"RAG completed in {elapsed_ms} ms — {len(chunks)} chunks, {len(sources)} sources"
        )

        return RAGResponse(
            question=question,
            answer=raw_answer,
            sources=sources,
            context_chunks=chunks,
            elapsed_ms=elapsed_ms,
            top_k_used=len(chunks),
        )

    def answer_stream(
        self, question: str, filters: dict | None = None
    ) -> tuple[Iterator[str], list[SearchResult]]:
        """Return (token_iterator, context_chunks) so the caller can stream tokens
        while having immediate access to source metadata."""
        if not question or not question.strip():
            raise ValueError("Question must not be empty.")

        question = question.strip()
        chunks = self._retrieve(question, filters)
        prompt = self._prompt.build(question, chunks)
        return self._llm.generate_stream(prompt), chunks

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _retrieve(self, question: str, filters: dict | None) -> list[SearchResult]:
        response = self._search.search_text(
            question,
            top_k=self._top_k,
            score_threshold=self._score_threshold,
            filters=filters,
        )
        return response.results

    @staticmethod
    def _deduplicated_sources(chunks: list[SearchResult]) -> list[CitedSource]:
        """One CitedSource per (file_name, page) pair, highest score wins."""
        seen: dict[tuple[str, int], CitedSource] = {}
        for chunk in chunks:
            key = (chunk.file_name, chunk.page)
            if key not in seen or chunk.score > seen[key].score:
                seen[key] = CitedSource(
                    file_name=chunk.file_name,
                    file_path=chunk.file_path,
                    page=chunk.page,
                    score=chunk.score,
                )
        return sorted(seen.values(), key=lambda s: s.score, reverse=True)
