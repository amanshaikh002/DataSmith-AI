# INFERA AI

A production-ready, multimodal AI agent platform that processes **Text, Images, PDFs, Videos, and Audio** simultaneously — extracts content, understands your intent, and intelligently executes multi-step tasks through a sophisticated three-phase execution pipeline using **LangGraph** orchestration backed by **Groq LLM** (Qwen 3.8 27B, with Gemini fallback).

---

## Architecture

The platform implements a three-phase execution pipeline:

```
Browser (React 18.3.1 + Vite 5.4.11 + Tailwind CSS 3.4.16)
    │  multipart/form-data (text + files[])
    │  ← SSE stream (real-time events + task execution updates)
    ▼
FastAPI 0.141.1 / Uvicorn 0.53.0  /api/chat
    │
    ├── PHASE 1: Intent Recognition & RAG
    │     ├─ Input Processing
    │     │   ├─ .jpg/.png   → Tesseract OCR (pytesseract 0.3.13)
    │     │   ├─ .pdf        → PyMuPDF 1.28.2 (text-layer extraction)
    │     │   ├─ .mp3/.wav/… → faster-whisper 1.2.1 (local, CPU int8)
    │     │   └─ YouTube URL → youtube-transcript-api 1.2.4
    │     │
    │     └─ RAG Pipeline
    │        ├─ text chunks → sentence-transformers 6.1.0 (local embeddings)
    │        ├─ embeddings   → FAISS-CPU 1.15.1 (in-memory vector index)
    │        └─ user query   → similarity_search(k=5)
    │
    ├── PHASE 2: Task Decomposition & Parallel Execution
    │     ├─ plan_tasks_node (async)        → LLM generates task execution graph
    │     ├─ validate_plan_node (async)     → Validates dependencies, circular checks
    │     ├─ execute_task_graph_node (async) → Runs tasks with asyncio.gather()
    │     └─ aggregate_results_node (async)  → Merges results for final response
    │
    ├── PHASE 3: Result Fusion & Response Generation
    │     └─ Synthesize outputs → Format response → Stream to client
    │
    └── LangGraph 0.2.76 State Machine
          ├─ Nodes: 4 async task execution nodes
          ├─ State: Conversation + execution plan + task results
          └─ astream(): Native async streaming with no nested event loops
```

## Tech Stack

| Layer | Technology | Version |
|---|---|---|
| **LLM / Agent Brain** | Groq (Qwen 3.8 27B) | Latest |
| **LLM Fallback** | Google Gemini 2.0 Flash (optional) | - |
| **Agent Orchestration** | LangGraph | 0.2.76 |
| **LLM Framework** | LangChain | 0.3.30 |
| **Embeddings** | sentence-transformers | 6.1.0 (local, no API cost) |
| **Vector Store** | FAISS-CPU | 1.15.1 (in-memory) |
| **Document Processing** | | |
| └─ PDFs | PyMuPDF (fitz) | 1.28.2 |
| └─ Images | pytesseract + Tesseract | 0.3.13 |
| └─ YouTube | youtube-transcript-api | 1.2.4 |
| **Audio Transcription** | faster-whisper | 1.2.1 (CTranslate2 backend) |
| **Web Content** | httpx | 0.28.1 |
| **Backend Server** | FastAPI + Uvicorn | 0.141.1 / 0.53.0 |
| **Streaming** | SSE via sse-starlette | 2.1.3 |
| **Frontend** | React + React Router | 18.3.1 / 7.18.4 |
| **Frontend Build** | Vite + TypeScript | 5.4.11 / 5.6.3 |
| **Styling** | Tailwind CSS + Lucide | 3.4.16 / 1.47.0 |
| **Deployment** | Docker + Docker Compose | Latest stable |
| **Testing** | pytest + pytest-asyncio | 9.2.0 / 1.5.0 |

---

## Setup

### 1. Clone & configure environment

```bash
git clone <repo-url>
cd Data-Smith
cp .env.example .env
# Edit .env — add GROQ_API_KEY (required for Groq LLM)
```

Get your free Groq API key at [console.groq.com](https://console.groq.com).  
*(Optional)* Get a Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey) if you want to switch to Gemini 2.0 Flash.

### 2. Run with Docker (recommended)

```bash
docker-compose up --build
# Open http://localhost:8000
```

### 3. Run locally for development

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend (separate terminal):**
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

---

## Project Structure

```
Data-Smith/
├── backend/
│   ├── app/
│   │   ├── agent/              # LangGraph workflow
│   │   │   ├── graph.py        # State machine definition
│   │   │   ├── nodes.py        # Async task nodes (plan, validate, execute, aggregate)
│   │   │   ├── state.py        # Conversation state schema
│   │   │   └── edges.py        # State transitions
│   │   ├── api/
│   │   │   └── routes.py       # FastAPI endpoints (/chat, /upload, /conversations)
│   │   ├── rag/                # Retrieval-Augmented Generation
│   │   │   ├── pipeline.py     # RAG embedding + retrieval
│   │   │   └── chunker.py      # Document chunking
│   │   ├── tools/              # Tool registry
│   │   │   ├── fetcher.py      # Web content fetching
│   │   │   ├── youtube.py      # YouTube transcript extraction
│   │   │   ├── extractor.py    # Data extraction
│   │   │   └── tasks.py        # Task execution
│   │   ├── models/             # Pydantic schemas
│   │   │   ├── schemas.py      # Request/response models
│   │   │   └── performance_schemas.py  # Telemetry models
│   │   ├── main.py             # FastAPI application
│   │   ├── llm_client.py       # Groq/Gemini LLM initialization
│   │   ├── config.py           # Configuration
│   │   └── telemetry.py        # Performance tracking
│   ├── requirements.txt        # Python dependencies
│   ├── Dockerfile              # Backend container config
│   └── .env                    # Environment variables
├── frontend/
│   ├── src/
│   │   ├── components/         # React components
│   │   │   ├── ChatWindow.tsx  # Message display
│   │   │   ├── TaskPlanTrace.tsx  # Task execution visualization
│   │   │   ├── Sidebar.tsx     # Conversation management
│   │   │   └── ...
│   │   ├── pages/              # Page components
│   │   ├── hooks/              # Custom React hooks
│   │   │   └── useSSEChat.ts   # SSE streaming logic
│   │   ├── api/                # API client
│   │   ├── App.tsx             # Main app component
│   │   └── main.tsx            # Entry point
│   ├── package.json            # NPM dependencies
│   ├── vite.config.ts          # Vite configuration
│   └── tailwind.config.ts      # Tailwind CSS config
├── docker-compose.yml          # Multi-container orchestration
├── VERSIONS.md                 # Detailed version information
├── PROJECT_STATUS.md           # Project status report
├── INFERA_AI_Project_Documentation.pdf  # Architecture docs
└── README.md                   # This file
```

---

## Deployment (Docker Compose)

```bash
docker-compose up --build
```

The docker-compose.yml orchestrates:
- **Backend service:** FastAPI on port 8000
- **Frontend service:** React via Vite on port 5173 (proxied to 8000)
- **Environment variables:** Loaded from `.env` file

For production deployment:

1. Push repo to GitHub
2. Set `ANTHROPIC_API_KEY` in your hosting environment
3. Deploy using Docker (Railway, Render, AWS ECS, Kubernetes, etc.)

**Note:** The application is stateless and production-ready with:
- ✅ Async event loop architecture (no nested loops)
- ✅ Proper error handling and validation
- ✅ Real-time SSE streaming
- ✅ Chat persistence with SQLite
- ✅ 41 passing test cases
- ✅ Performance monitoring via telemetry

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ | — | Groq API key (primary LLM provider) |
| `GROQ_MODEL` | ✗ | `qwen/qwen3.8-27b` | Groq model: `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `gemma2-9b-it` |
| `GEMINI_API_KEY` | ✗ | — | Switches to Gemini 2.0 Flash when set |
| `CORS_ORIGINS` | ✗ | `http://localhost:5173,http://localhost:8000` | Comma-separated CORS origins |
| `MAX_FILE_SIZE_MB` | ✗ | `50` | Max file upload size (MB) |
| `WHISPER_MODEL` | ✗ | `base` | Audio transcription model: `tiny`, `base`, `small`, `medium` |

---

## Features

### Core Capabilities

✅ **Multimodal Input Processing**
- Text queries with real-time processing
- Image OCR (Tesseract) for text extraction
- PDF parsing (PyMuPDF) with text layer support
- YouTube transcript extraction
- Web content fetching and analysis
- Audio transcription (faster-whisper, local CPU)

✅ **Intelligent Task Decomposition**
- LLM-driven task graph generation
- Dependency tracking and validation
- Circular dependency detection
- Parallel task execution with asyncio.gather()
- Proper error handling and task skipping on failures

✅ **RAG Pipeline**
- Local embeddings via sentence-transformers (no API cost)
- In-memory vector search with FAISS
- Document chunking and context retrieval
- Multi-query similarity search

✅ **Real-Time Streaming**
- Server-Sent Events (SSE) for live updates
- Task execution progress updates
- Cost tracking and performance metrics
- No WebSocket complexity

✅ **Chat Persistence**
- Conversation history with SQLite
- No duplicate entries in sidebar
- Automatic conversation ID management
- Message deduplication
- Conversation search and selection

✅ **Performance Monitoring**
- Token usage tracking
- LLM API cost calculation
- Task execution timing
- End-to-end latency metrics
- Performance dashboard

### UI/UX Components

- **ChatWindow:** Real-time message display with markdown support
- **TaskPlanTrace:** Visual task dependency graph and execution progress
- **Sidebar:** Recent conversations with search and sorting
- **InputArea:** File upload with drag-and-drop support
- **CostBadge:** Real-time LLM API cost tracking
- **ExtractedPanel:** Document data extraction display

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/chat` | Stream chat completion with task decomposition |
| POST | `/upload` | Upload and process documents for RAG context |
| GET | `/conversations` | List all conversations with pagination |
| GET | `/conversations/{id}` | Fetch specific conversation with messages |
| DELETE | `/conversations/{id}` | Delete a conversation |
| GET | `/performance` | Retrieve performance metrics and analytics |
| GET | `/health` | Health check endpoint |

---

## Key Design Decisions

### 1. Groq (Qwen 3.8 27B) over Anthropic Claude
Groq provides superior speed with the latest Qwen 3.8 27B model, which offers excellent reasoning at a fraction of the latency of larger models. The free tier includes 200K tokens/day, making it ideal for development and testing. Fallback to Gemini 2.0 Flash when configured for redundancy.

### 2. Local Embeddings (sentence-transformers) over API
Local embeddings with FAISS eliminate per-request API costs, reduce latency, and ensure privacy. Sentence-transformers provides production-grade embeddings (384-768 dims) without requiring GPU acceleration.

### 3. faster-whisper Local over API-based Transcription
Local audio transcription keeps data private, reduces API costs, and provides offline capability. CTranslate2 backend offers 2-10x speedup over CPU-only implementation while maintaining reasonable memory footprint (~150 MB).

### 4. Tesseract over EasyOCR
Tesseract is a thin system binary wrapper (~50 MB) vs EasyOCR's 500 MB model weights. For resource-constrained deployments (containers, edge devices), Tesseract provides the best memory-to-accuracy tradeoff.

### 5. PyMuPDF over pdfplumber/pypdf
PyMuPDF (fitz) provides direct text-layer extraction without OCR overhead, making PDF processing 10-50x faster for text-based PDFs. Fallback to Tesseract for scanned documents.

### 6. LangGraph State Machine over bare LangChain
LangGraph provides explicit node/edge control, enabling:
- Conditional routing (plan validation, error handling)
- Streaming intermediate state to client after each node
- Proper async/await without nested event loops
- State persistence and checkpointing

### 7. SSE over WebSockets
SSE is simpler, stateless, and works through HTTP proxies without additional configuration. Perfect for one-way streaming of structured events (task updates, final response). No persistent connection required.

### 8. Async/Await throughout with astream()
Native async/await eliminates the "nested event loop" problem. LangGraph's astream() properly consumes async generators without blocking.

## Architecture Highlights

### Three-Phase Execution Pipeline

**Phase 1: Intent Recognition & RAG**
- Parse multimodal inputs (text, files, URLs)
- Build RAG context from documents
- Retrieve relevant information for the query

**Phase 2: Task Decomposition & Execution**
- LLM generates task execution graph with dependencies
- Validate graph (no circular deps, all deps resolvable)
- Execute tasks in parallel (respecting dependencies)
- Aggregate results as they complete

**Phase 3: Result Fusion & Response**
- Synthesize outputs from all tasks
- Generate final coherent response
- Stream to client via SSE
- Track costs and performance

### Async Architecture

```python
# No asyncio.run() or nested loops
async def plan_tasks_node(state):
    # All operations use await, not blocking calls
    result = await llm.ainvoke(...)
    return state

# Route uses astream(), not stream()
async for event in graph.astream(input_state, ...):
    yield json.dumps(event)  # SSE chunk
```

### Error Handling

- Input validation with Pydantic (type safety)
- Circular dependency detection in task graphs
- Graceful fallbacks (e.g., faster-whisper if Groq fails)
- Task skipping on dependency failure
- User-friendly error messages in chat

## Testing & Quality Assurance

✅ **41 Passing Unit Tests**
- Async graph integration tests
- Phase 2 task decomposition tests
- Plan validation (circular deps, duplicate IDs, etc.)
- Task execution (parallel, sequential, failure handling)
- Regression tests for async fixes

✅ **Frontend Verification**
- TypeScript strict mode (no implicit any)
- Vite build: 395.41 KB (118.81 KB gzip)
- Component tests via React hooks

✅ **Performance Benchmarks**
- Phase 1 (Intent + RAG): 2-3 seconds
- Phase 2 (Decomposition): 1-2 seconds
- Phase 2 (Execution): 3-5 seconds (task-dependent)
- Phase 3 (Fusion): 1 second
- **Total end-to-end:** 7-11 seconds

## Documentation

📄 **VERSIONS.md** — Detailed dependency versions and specifications  
📄 **PROJECT_STATUS.md** — Comprehensive project status and architecture  
📄 **INFERA_AI_Project_Documentation.pdf** — Full 10-section technical documentation
