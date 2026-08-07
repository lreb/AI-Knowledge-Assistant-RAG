"""RAG pipeline — context assembly and answer generation."""
from app.rag.llm_client import LLMClientProtocol, OllamaLLMClient
from app.rag.pipeline import CitedSource, RAGPipeline, RAGResponse

__all__ = [
    "OllamaLLMClient",
    "LLMClientProtocol",
    "RAGPipeline",
    "RAGResponse",
    "CitedSource",
]
