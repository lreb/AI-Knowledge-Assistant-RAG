"""Settings unit tests."""
from app.config.settings import Settings


def test_settings_defaults() -> None:
    s = Settings()
    assert s.app_name == "AI Knowledge Assistant"
    assert s.ollama_llm_model == "qwen3:8b"
    assert s.ollama_embed_model == "nomic-embed-text"
    assert s.chunk_size == 800
    assert s.chunk_overlap == 100
    assert s.top_k == 5
