"""Prompt templates for the RAG pipeline."""
from app.services.vector_store import SearchResult

_SYSTEM_TEMPLATE = """\
You are an expert technical assistant. Answer the user's question using ONLY the context provided below.
If the answer cannot be found in the context, say so clearly — do NOT invent information.
Always cite your sources at the end of the answer using the format shown.
Be concise and precise.
"""

_CONTEXT_ITEM_TEMPLATE = """\
[Source {index}] {file_name} (page {page})
{text}
"""

_USER_TEMPLATE = """\
Context:
{context}

Question: {question}

Instructions:
- Answer based solely on the context above.
- At the end, list the sources you used in this format:
  Sources:
  - <file_name>, page <page>
"""


class RAGPromptBuilder:
    """Assemble a single prompt string from a question and retrieved chunks."""

    def build(self, question: str, chunks: list[SearchResult]) -> str:
        """Return a complete prompt ready to send to the LLM."""
        context_parts = [
            _CONTEXT_ITEM_TEMPLATE.format(
                index=i + 1,
                file_name=chunk.file_name,
                page=chunk.page,
                text=chunk.text.strip(),
            )
            for i, chunk in enumerate(chunks)
        ]
        context = "\n---\n".join(context_parts) if context_parts else "No context available."
        user_block = _USER_TEMPLATE.format(context=context, question=question)
        return f"{_SYSTEM_TEMPLATE}\n{user_block}"
