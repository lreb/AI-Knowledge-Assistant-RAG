from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "AI Knowledge Assistant"
    debug: bool = False

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen3:8b"
    ollama_embed_model: str = "nomic-embed-text"

    # ChromaDB
    chroma_persist_dir: str = str(BASE_DIR / "chroma")
    chroma_collection_name: str = "knowledge"

    # Knowledge repository
    knowledge_dir: str = str(BASE_DIR / "knowledge")

    # Chunking
    chunk_size: int = 800
    chunk_overlap: int = 100

    # Retrieval
    top_k: int = 5

    # LLM timeouts (seconds) — increase if the local model is slow to respond
    llm_timeout_connect: float = 5.0
    llm_timeout_read: float = 300.0
    llm_timeout_write: float = 30.0

    # API server
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Logging
    log_level: str = "INFO"
    log_dir: str = str(BASE_DIR / "cache" / "logs")


settings = Settings()
