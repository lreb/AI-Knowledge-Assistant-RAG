# AI Knowledge Assistant

A local-first AI assistant that indexes technical documents and answers engineering questions using Retrieval-Augmented Generation (RAG), a local LLM, and an intelligent LangGraph agent.

---

## Features

- Semantic search over local PDF, DOCX, Markdown, and HTML documents
- Source citations (document + page) for every answer
- Fully offline — no data leaves the machine
- Optional Internet search when local knowledge is insufficient
- Modular architecture — swap models, vector stores, or loaders independently

---

## Technology Stack

| Layer              | Technology          |
|--------------------|---------------------|
| Language           | Python 3.12+        |
| LLM Runtime        | Ollama              |
| Language Model     | Qwen3 8B            |
| Embedding Model    | nomic-embed-text    |
| Vector Database    | ChromaDB            |
| RAG Framework      | LlamaIndex          |
| Agent Framework    | LangGraph           |
| API                | FastAPI             |
| Configuration      | Pydantic Settings   |
| Logging            | Loguru              |
| Testing            | Pytest              |

---

## Prerequisites

| Requirement | Version  | Notes |
|-------------|----------|-------|
| Python      | 3.12+    | [python.org](https://www.python.org/downloads/) |
| Ollama      | latest   | [ollama.com](https://ollama.com) |
| uv          | latest   | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| Tesseract   | 5+       | Required only for scanned PDFs |

> **Tip:** `uv` is the recommended package manager — it is significantly faster than pip and handles virtual environments automatically.

---

## 1. Install Ollama

Download and install Ollama from [ollama.com](https://ollama.com), then start the server:

```bash
ollama serve
```

Pull the required models (only needed once):

```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

Verify Ollama is running:

```bash
curl http://localhost:11434
# Expected: Ollama is running
```

---

## 2. Install uv

**Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## 3. Clone and Set Up the Project

```bash
git clone <repo-url>
cd knowledge-assistant
```

Create a virtual environment and install all development dependencies:

```bash
uv venv
uv pip install -e ".[dev]"
```

To install document processing support as well:

```bash
uv pip install -e ".[dev,document]"
```

To install everything at once:

```bash
uv pip install -e ".[all,dev]"
```

> The virtual environment is created at `.venv/`. Activate it with:
> - **Windows:** `.venv\Scripts\activate`
> - **macOS/Linux:** `source .venv/bin/activate`

---

## 4. Configure Environment

Copy the template and edit the values:

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Key settings in `.env`:

```env
OLLAMA_BASE_URL=http://localhost:11434   # Ollama server URL
OLLAMA_LLM_MODEL=qwen3:8b               # LLM model name
OLLAMA_EMBED_MODEL=nomic-embed-text      # Embedding model name
KNOWLEDGE_DIR=./knowledge               # Path to your documents
CHUNK_SIZE=800                          # Characters per chunk
TOP_K=5                                 # Number of retrieved chunks
LOG_LEVEL=INFO                          # DEBUG | INFO | WARNING | ERROR
```

---

## 5. Install Pre-commit Hooks

```bash
pre-commit install
```

This runs Ruff and Black automatically on every `git commit`.

---

## 6. Add Your Documents

Place PDF, DOCX, Markdown, or TXT files inside the `knowledge/` folder:

```
knowledge/
├── Automotive/
│   └── Toyota/
├── Software/
│   ├── DotNet/
│   ├── Angular/
│   └── SQL/
├── Manuals/
└── Notes/
```

---

## Running the Application

> **Note:** The API is implemented in upcoming releases (v0.6). The indexing script is available from v0.3 (see below).

```bash
# Index your knowledge folder
python -c "
from pathlib import Path
from app.indexing.indexer import DocumentIndexer
summary = DocumentIndexer().index_directory(Path('knowledge'))
print(summary)
"

# Run a semantic search query (available from v0.4)
python -c "
from app.search import SemanticSearchEngine
engine = SemanticSearchEngine()
response = engine.search_text('Toyota P0500 VSS sensor', top_k=5)
for r in response.results:
    print(f'[{r.score:.2f}] {r.file_name} p.{r.page} — {r.text[:80]}')
"

# Ask a question using the RAG pipeline (available from v0.5)
python -c "
from app.rag.pipeline import RAGPipeline
pipeline = RAGPipeline()
result = pipeline.answer('What does fault code P0500 mean on a Toyota Tacoma?')
print(result.answer)
for src in result.sources:
    print(f'  - {src.file_name}, page {src.page}')
"

# Start the FastAPI server (available from v0.6)
uvicorn app.api.main:app --reload --port 8000
```

---

## Running Tests

> **Note:** On Windows, use `python -m pytest` instead of bare `pytest` to avoid script trampoline issues with `uv`. All commands below work on **Windows, macOS, and Linux**.

Run the full test suite:

```bash
python -m pytest
```

Run only unit tests:

```bash
python -m pytest tests/unit
```

Run with verbose output:

```bash
python -m pytest -v
```

Run with coverage report:

```bash
python -m pytest --cov=app --cov-report=html
# Open htmlcov/index.html to view the report
```

**Alternative (if you prefer `uv run`):**

```bash
uv run pytest -v
uv run pytest tests/unit
uv run pytest --cov=app --cov-report=html
```

---

## Linting and Formatting

```bash
# Check for linting issues
ruff check .

# Auto-fix linting issues
ruff check . --fix

# Format code
black .

# Run both (same as pre-commit)
ruff check . --fix && black .
```

---

## Project Structure

```
knowledge-assistant/
├── app/
│   ├── agents/        # LangGraph agent and tool orchestration
│   ├── api/           # FastAPI endpoints
│   ├── config/        # Pydantic Settings (settings.py)
│   ├── embeddings/    # Embedding generation
│   ├── indexing/      # Document chunking and indexing
│   ├── loaders/       # Document parsers (PDF, DOCX, Markdown, ...)
│   ├── models/        # Domain models and schemas
│   ├── prompts/       # LLM prompt templates
│   ├── rag/           # RAG pipeline
│   ├── search/        # Semantic and hybrid search
│   ├── services/      # Application services
│   ├── tools/         # Agent tools
│   └── utils/         # Shared utilities (logger)
├── knowledge/         # Local documents (not tracked by git)
├── chroma/            # ChromaDB persistent storage (auto-generated)
├── cache/logs/        # Application logs (auto-generated)
├── tests/
│   ├── unit/
│   └── integration/
├── scripts/
├── docs/
├── pyproject.toml
└── .env.example
```

---

## Development Roadmap

| Release | Features                        | Status      |
|---------|---------------------------------|-------------|
| v0.1    | Project foundation              | ✅ Done      |
| v0.2    | Document processing             | ✅ Done      |
| v0.3    | Embeddings + ChromaDB           | ✅ Done      |
| v0.4    | Semantic search                 | ✅ Done      |
| v0.5    | RAG pipeline                    | ✅ Done      |
| v0.6    | Local LLM integration           | Not Started |
| v0.7    | AI Agent (LangGraph)            | Not Started |
| v0.8    | Knowledge repository automation |
| v0.9    | Internet search                 |
| v1.0    | MVP complete                    |
