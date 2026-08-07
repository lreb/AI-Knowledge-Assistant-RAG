"""Unit tests for RAGPipeline — all I/O is mocked."""
from unittest.mock import MagicMock

import pytest

from app.prompts.rag_prompt import RAGPromptBuilder
from app.rag.pipeline import CitedSource, RAGPipeline, RAGResponse
from app.search.models import SearchResponse
from app.search.semantic_search import SemanticSearchEngine
from app.services.vector_store import SearchResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_chunk(
    file_name: str = "manual.pdf",
    page: int = 1,
    score: float = 0.85,
    text: str = "Some relevant text.",
) -> SearchResult:
    return SearchResult(
        text=text,
        score=score,
        file_path=f"/docs/{file_name}",
        file_name=file_name,
        page=page,
        title="",
        chunk_index=0,
    )


def _make_pipeline(
    chunks: list[SearchResult] | None = None,
    llm_answer: str = "Generated answer.",
) -> RAGPipeline:
    search = MagicMock(spec=SemanticSearchEngine)
    search.search_text.return_value = SearchResponse(
        query="test",
        results=chunks or [],
        total_found=len(chunks or []),
        search_time_ms=10.0,
    )
    llm = MagicMock()
    llm.generate.return_value = llm_answer

    return RAGPipeline(
        search_engine=search,
        llm_client=llm,
        prompt_builder=RAGPromptBuilder(),
    )


# ---------------------------------------------------------------------------
# answer — happy path
# ---------------------------------------------------------------------------

def test_answer_returns_rag_response() -> None:
    pipeline = _make_pipeline(chunks=[_make_chunk()])
    result = pipeline.answer("What is P0500?")
    assert isinstance(result, RAGResponse)


def test_answer_contains_llm_output() -> None:
    pipeline = _make_pipeline(chunks=[_make_chunk()], llm_answer="P0500 means VSS fault.")
    result = pipeline.answer("What is P0500?")
    assert result.answer == "P0500 means VSS fault."


def test_answer_preserves_question() -> None:
    pipeline = _make_pipeline()
    result = pipeline.answer("Explain the ECM circuit.")
    assert result.question == "Explain the ECM circuit."


def test_answer_returns_sources() -> None:
    chunks = [_make_chunk("repair.pdf", 10, 0.9), _make_chunk("ewd.pdf", 5, 0.8)]
    pipeline = _make_pipeline(chunks=chunks)
    result = pipeline.answer("test")
    assert len(result.sources) == 2


def test_answer_deduplicates_sources_by_page() -> None:
    # Two chunks from the same page — should produce one source entry.
    chunks = [_make_chunk("manual.pdf", 42, 0.9), _make_chunk("manual.pdf", 42, 0.7)]
    pipeline = _make_pipeline(chunks=chunks)
    result = pipeline.answer("test")
    assert len(result.sources) == 1
    assert result.sources[0].score == 0.9  # highest score wins


def test_answer_sources_sorted_by_score_desc() -> None:
    chunks = [_make_chunk("a.pdf", 1, 0.5), _make_chunk("b.pdf", 2, 0.95)]
    pipeline = _make_pipeline(chunks=chunks)
    result = pipeline.answer("test")
    assert result.sources[0].score > result.sources[1].score


def test_answer_elapsed_ms_is_positive() -> None:
    pipeline = _make_pipeline(chunks=[_make_chunk()])
    result = pipeline.answer("test")
    assert result.elapsed_ms > 0


def test_answer_top_k_used_matches_chunks() -> None:
    chunks = [_make_chunk("a.pdf"), _make_chunk("b.pdf"), _make_chunk("c.pdf")]
    pipeline = _make_pipeline(chunks=chunks)
    result = pipeline.answer("test")
    assert result.top_k_used == 3


# ---------------------------------------------------------------------------
# answer — edge cases
# ---------------------------------------------------------------------------

def test_answer_raises_on_empty_question() -> None:
    pipeline = _make_pipeline()
    with pytest.raises(ValueError, match="must not be empty"):
        pipeline.answer("")


def test_answer_raises_on_whitespace_question() -> None:
    pipeline = _make_pipeline()
    with pytest.raises(ValueError, match="must not be empty"):
        pipeline.answer("   ")


def test_answer_with_no_chunks_still_calls_llm() -> None:
    pipeline = _make_pipeline(chunks=[], llm_answer="I don't know.")
    result = pipeline.answer("Unknown topic")
    assert result.answer == "I don't know."
    assert result.sources == []


def test_answer_strips_whitespace_from_question() -> None:
    pipeline = _make_pipeline()
    result = pipeline.answer("  What is this?  ")
    assert result.question == "What is this?"


# ---------------------------------------------------------------------------
# answer_stream
# ---------------------------------------------------------------------------

def test_answer_stream_returns_iterator_and_chunks() -> None:
    chunks = [_make_chunk()]
    search = MagicMock(spec=SemanticSearchEngine)
    search.search_text.return_value = SearchResponse(
        query="test", results=chunks, total_found=1, search_time_ms=5.0
    )
    llm = MagicMock()
    llm.generate_stream.return_value = iter(["Hello", " world"])

    pipeline = RAGPipeline(
        search_engine=search,
        llm_client=llm,
        prompt_builder=RAGPromptBuilder(),
    )
    token_iter, returned_chunks = pipeline.answer_stream("test question")
    assert list(token_iter) == ["Hello", " world"]
    assert returned_chunks == chunks


def test_answer_stream_raises_on_empty_question() -> None:
    pipeline = _make_pipeline()
    with pytest.raises(ValueError, match="must not be empty"):
        pipeline.answer_stream("")


# ---------------------------------------------------------------------------
# CitedSource
# ---------------------------------------------------------------------------

def test_cited_source_fields() -> None:
    source = CitedSource(file_name="x.pdf", file_path="/x.pdf", page=3, score=0.7)
    assert source.file_name == "x.pdf"
    assert source.page == 3
