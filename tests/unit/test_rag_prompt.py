"""Unit tests for RAGPromptBuilder."""
from app.prompts.rag_prompt import RAGPromptBuilder
from app.services.vector_store import SearchResult


def _make_chunk(file_name: str = "manual.pdf", page: int = 1, text: str = "Sample text.") -> SearchResult:
    return SearchResult(
        text=text,
        score=0.9,
        file_path=f"/docs/{file_name}",
        file_name=file_name,
        page=page,
        title="",
        chunk_index=0,
    )


def test_prompt_contains_question() -> None:
    builder = RAGPromptBuilder()
    prompt = builder.build("What is P0500?", [_make_chunk()])
    assert "What is P0500?" in prompt


def test_prompt_contains_chunk_text() -> None:
    builder = RAGPromptBuilder()
    prompt = builder.build("question", [_make_chunk(text="VSS sensor info")])
    assert "VSS sensor info" in prompt


def test_prompt_contains_file_and_page() -> None:
    builder = RAGPromptBuilder()
    prompt = builder.build("question", [_make_chunk(file_name="repair.pdf", page=42)])
    assert "repair.pdf" in prompt
    assert "42" in prompt


def test_prompt_indexes_multiple_sources() -> None:
    builder = RAGPromptBuilder()
    chunks = [_make_chunk("a.pdf", 1), _make_chunk("b.pdf", 2)]
    prompt = builder.build("question", chunks)
    assert "[Source 1]" in prompt
    assert "[Source 2]" in prompt


def test_prompt_handles_empty_chunks() -> None:
    builder = RAGPromptBuilder()
    prompt = builder.build("question", [])
    assert "No context available." in prompt


def test_prompt_contains_system_instructions() -> None:
    builder = RAGPromptBuilder()
    prompt = builder.build("question", [_make_chunk()])
    # System preamble should always be present
    assert "expert technical assistant" in prompt.lower()
