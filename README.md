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

## Quick Start (Summary)

```
1. Install Ollama and pull models
2. Install uv
3. Clone the repo and install dependencies
4. Copy .env.example → .env
5. Add documents to knowledge/
6. Start the API server
7. Index your documents
8. Ask questions
```

---

## Step 1 — Install Ollama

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

```powershell
# Windows (PowerShell)
Invoke-WebRequest -Uri http://localhost:11434 -UseBasicParsing | Select-Object -ExpandProperty Content
# Expected output: Ollama is running
```

```bash
# macOS / Linux
curl http://localhost:11434
# Expected: Ollama is running
```

> **Note:** Ollama must be running whenever you use the assistant. If you close the terminal, run `ollama serve` again.

---

## Step 2 — Install uv

**Windows (PowerShell):**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Restart your terminal after installation.

---

## Step 3 — Clone and Set Up the Project

```bash
git clone <repo-url>
cd AI-Knowledge-Assistant-RAG
```

Create a virtual environment:

```bash
uv venv
```

Activate it:

```powershell
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install all dependencies including the API server:

```bash
uv pip install -e ".[dev,api]"
```

To also install document processing support (PDF, DOCX, OCR):

```bash
uv pip install -e ".[dev,api,document]"
```

To install everything at once:

```bash
uv pip install -e ".[all,dev]"
```

Verify the installation:

```bash
python -c "import fastapi, chromadb, httpx; print('OK')"
# Expected: OK
```

---

## Step 4 — Configure Environment

Copy the template:

```powershell
# Windows
copy .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

All available settings in `.env`:

```env
# Application
APP_NAME="AI Knowledge Assistant"
DEBUG=false

# Ollama
OLLAMA_BASE_URL=http://localhost:11434   # Ollama server URL
OLLAMA_LLM_MODEL=qwen3:8b               # LLM model for answer generation
OLLAMA_EMBED_MODEL=nomic-embed-text      # Model for embedding generation

# ChromaDB (vector database)
CHROMA_PERSIST_DIR=./chroma             # Where vectors are stored on disk
CHROMA_COLLECTION_NAME=knowledge        # Collection name inside ChromaDB

# Knowledge repository
KNOWLEDGE_DIR=./knowledge               # Root folder for your documents

# Chunking
CHUNK_SIZE=800                          # Characters per chunk
CHUNK_OVERLAP=100                       # Overlap between consecutive chunks

# Retrieval
TOP_K=5                                 # Number of chunks returned per query

# LLM timeouts (seconds) — increase if qwen3:8b is slow to start on your machine
LLM_TIMEOUT_CONNECT=5.0
LLM_TIMEOUT_READ=300.0                  # 5 minutes — sufficient for local 8B models
LLM_TIMEOUT_WRITE=30.0

# API server
API_HOST=0.0.0.0
API_PORT=8000

# Logging
LOG_LEVEL=INFO                          # DEBUG | INFO | WARNING | ERROR
LOG_DIR=./cache/logs
```

> **Timeout tip:** If you see timeout errors on first use, the model is still loading into RAM. The default 300 s read timeout is intentionally generous. You can increase `LLM_TIMEOUT_READ` further if needed.

---

## Step 5 — Install Pre-commit Hooks (optional, for developers)

```bash
pre-commit install
```

This runs Ruff and Black automatically on every `git commit`.

---

## Step 6 — Add Your Documents

Place supported files inside the `knowledge/` folder. Any subdirectory structure is fine:

```
knowledge/
├── Automotive/
│   └── Toyota/
│       ├── RepairManual.pdf
│       └── EWD.pdf
├── Software/
│   ├── DotNet/
│   ├── Angular/
│   └── SQL/
├── Manuals/
└── Notes/
```

**Supported formats:** `.pdf`, `.docx`, `.txt`, `.md`, `.html`, `.json`

---

## Step 7 — Start the API Server

Make sure the virtual environment is activated, then run:

```bash
uvicorn app.api.main:app --reload --port 8000
```

Expected startup output:

```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Starting AI Knowledge Assistant API — model=qwen3:8b
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Open the interactive API docs in your browser:

```
http://localhost:8000/docs
```

---

## Step 8 — Index Your Documents

**Via the API (recommended):**

```powershell
# Windows (PowerShell)
Invoke-WebRequest -Uri http://localhost:8000/api/v1/index `
  -Method POST `
  -ContentType "application/json" `
  -Body '{}' | Select-Object -ExpandProperty Content
```

```bash
# macOS / Linux
curl -X POST http://localhost:8000/api/v1/index \
  -H "Content-Type: application/json" \
  -d '{}'
```

To index a specific directory instead of the default `knowledge/`:

```bash
curl -X POST http://localhost:8000/api/v1/index \
  -H "Content-Type: application/json" \
  -d '{"directory": "/path/to/your/docs"}'
```

Expected response:

```json
{
  "indexed": 12,
  "failed": 0,
  "skipped": 3,
  "elapsed_ms": 45230.5
}
```

**Via Python (alternative):**

```bash
python -c "
from pathlib import Path
from app.indexing.indexer import DocumentIndexer
summary = DocumentIndexer().index_directory(Path('knowledge'))
print(summary)
"
```

> **Note:** Indexing generates embeddings for every chunk using `nomic-embed-text`. This requires Ollama to be running. Large document sets may take several minutes on first run. Subsequent runs skip already-indexed files automatically.

---

## Using the API

### Check Health

```powershell
# Windows (PowerShell)
Invoke-WebRequest -Uri http://localhost:8000/health | Select-Object -ExpandProperty Content
```

```bash
curl http://localhost:8000/health
```

Response:

```json
{
  "status": "ok",
  "ollama_reachable": true,
  "model": "qwen3:8b",
  "version": "0.6.0"
}
```

If `ollama_reachable` is `false`, run `ollama serve` in a separate terminal.

---

### Ask a Question (full response)

```powershell
# Windows (PowerShell)
Invoke-WebRequest -Uri http://localhost:8000/api/v1/ask `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"question": "What does fault code P0500 mean on a Toyota Tacoma?"}' |
  Select-Object -ExpandProperty Content
```

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What does fault code P0500 mean on a Toyota Tacoma?"}'
```

Response:

```json
{
  "question": "What does fault code P0500 mean on a Toyota Tacoma?",
  "answer": "P0500 is a Vehicle Speed Sensor (VSS) malfunction code...",
  "sources": [
    { "file_name": "RepairManual.pdf", "page": 421, "score": 0.92, "file_path": "..." },
    { "file_name": "EWD.pdf",          "page": 198, "score": 0.87, "file_path": "..." }
  ],
  "elapsed_ms": 4312.5,
  "top_k_used": 5
}
```

Optional parameters:

```json
{
  "question": "What does fault code P0500 mean?",
  "top_k": 10,
  "score_threshold": 0.5,
  "filters": { "file_name": "RepairManual.pdf" }
}
```

Filter notes:

- `filters` must be a flat key/value object (string, number, or boolean values).
- Do not send nested objects like `{"additionalProp1": {}}` (Swagger placeholder style), because ChromaDB rejects that shape.
- Common examples:

```json
{ "filters": { "file_name": "RepairManual.pdf" } }
```

```json
{ "filters": { "page": 421 } }
```

---

### Ask a Question (streaming)

Tokens are delivered as Server-Sent Events. Each line is a JSON object:

```bash
curl -X POST http://localhost:8000/api/v1/ask/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "Explain the VSS circuit on a Tacoma"}'
```

Stream output:

```
data: {"token": "The"}
data: {"token": " Vehicle"}
data: {"token": " Speed"}
...
data: {"done": true, "sources": [...]}
```

---

### Semantic Search (no LLM)

Returns the most relevant document chunks without generating an answer — useful for exploring what was indexed:

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "VSS sensor wiring diagram", "top_k": 5}'
```

Response:

```json
{
  "query": "VSS sensor wiring diagram",
  "results": [
    {
      "text": "The VSS signal wire connects pin E9 of the ECM...",
      "score": 0.91,
      "file_name": "EWD.pdf",
      "page": 198,
      "chunk_index": 3,
      "file_path": "..."
    }
  ],
  "total_found": 5,
  "search_time_ms": 112.4
}
```

---

### REST API Reference

| Method | Path                  | Description                                  |
|--------|-----------------------|----------------------------------------------|
| GET    | `/health`             | Service status and Ollama connectivity check |
| POST   | `/api/v1/ask`         | Ask a question — returns full RAG answer     |
| POST   | `/api/v1/ask/stream`  | Ask a question — streams tokens via SSE      |
| POST   | `/api/v1/search`      | Semantic search without LLM generation       |
| POST   | `/api/v1/index`       | Index a local directory of documents         |

Full interactive documentation: `http://localhost:8000/docs`

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `503 Service Unavailable` on any endpoint | Ollama is not running | Run `ollama serve` in a separate terminal |
| `health` returns `ollama_reachable: false` | Ollama is not running or wrong port | Run `ollama serve`; verify `OLLAMA_BASE_URL` in `.env` |
| Indexing returns `indexed: 0` | No supported files found | Check `KNOWLEDGE_DIR` in `.env`; verify files are `.pdf`, `.docx`, `.txt`, `.md`, `.html`, or `.json` |
| Answer is very slow (> 60 s) | Model cold-start on first request | Normal — subsequent requests are faster once the model is in RAM |
| `ReadTimeout` error | Model taking too long | Increase `LLM_TIMEOUT_READ` in `.env` (e.g. `600.0`) |
| `ModuleNotFoundError: No module named 'fastapi'` | Missing API dependencies | Run `uv pip install -e ".[api]"` |
| `ModuleNotFoundError: No module named 'chromadb'` | Missing vector DB dependencies | Run `uv pip install -e ".[all,dev]"` |
| `Expected operator expression to have exactly one operator, got {} in query.` | Invalid `filters` shape passed to ChromaDB | Send a flat filter object only (e.g. `{"file_name":"RepairManual.pdf"}`) or omit `filters` |
| Answer says "cannot find information in context" | Documents not indexed yet | Run `POST /api/v1/index` first |
| Low-quality answers | `score_threshold` too low or `top_k` too small | Increase `TOP_K` in `.env` or pass `top_k` in the request body |

---

## Running Tests

> **Note:** On Windows, use `python -m pytest` instead of bare `pytest` to avoid script trampoline issues with `uv`.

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
AI-Knowledge-Assistant-RAG/
├── app/
│   ├── api/           # FastAPI app, routes, and request/response models
│   │   ├── main.py    # FastAPI application entry point
│   │   ├── models.py  # Pydantic request/response schemas
│   │   └── routes/    # health, ask, search, index
│   ├── agents/        # LangGraph agent (v0.7)
│   ├── config/        # Pydantic Settings (settings.py)
│   ├── embeddings/    # Embedding generation (OllamaEmbedder)
│   ├── indexing/      # Document chunking and indexing pipeline
│   ├── loaders/       # Document parsers (PDF, DOCX, Markdown, ...)
│   ├── models/        # Domain models
│   ├── prompts/       # RAG prompt templates
│   ├── rag/           # RAG pipeline and Ollama LLM client
│   ├── search/        # Semantic search engine
│   ├── services/      # ChromaDB vector store service
│   ├── tools/         # Agent tools (v0.7)
│   └── utils/         # Shared utilities (logger)
├── knowledge/         # Your documents — not tracked by git
├── chroma/            # ChromaDB persistent storage — auto-generated
├── cache/logs/        # Application logs — auto-generated
├── tests/
│   ├── unit/          # Unit tests (all I/O mocked)
│   └── integration/   # Integration tests (requires running services)
├── scripts/
├── docs/
├── pyproject.toml
├── .env.example
└── README.md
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
| v0.6    | Local LLM integration + API     | ✅ Done      |
| v0.7    | AI Agent (LangGraph)            | Not Started |
| v0.8    | Knowledge repository automation | Not Started |
| v0.9    | Internet search                 | Not Started |
| v1.0    | MVP complete                    | Not Started |

