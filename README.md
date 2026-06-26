# AgentSmith AI

A deployed, agentic application that accepts **Text, Images, PDFs, and Audio** simultaneously — extracts content, understands your intent, and autonomously executes multi-step tasks using a **LangGraph** agent backed by **Groq** (or Gemini as an optional upgrade).

---

## Architecture

```
Browser (React + Vite + Tailwind)
    │  multipart/form-data (text + files[])
    │  ← SSE stream (real-time events)
    ▼
FastAPI  /api/chat
    │
    ├── Input Pipeline (local / zero-cost)
    │     .jpg/.png  → Tesseract OCR (pytesseract)
    │     .pdf       → PyMuPDF  (text-layer extraction)
    │     .mp3/.wav/.m4a/…
    │               → Groq Whisper API (primary — zero memory)
    │               → faster-whisper local (fallback, CPU int8)
    │
    ├── RAG Pipeline
    │     text chunks → sentence-transformers (local embeddings)
    │                 → FAISS in-memory index
    │     user query  → similarity_search(k=5)
    │
    ├── LangGraph Agent
    │     extract_inputs → build_rag_index → detect_intent
    │       → [clarification?] ask_followup  (halt)
    │       → plan_tools → estimate_cost → rag_retrieve
    │       → execute_tools → synthesize
    │
    └── Tool Registry (8 tools)
          extract_text · fetch_youtube_transcript · fetch_url
          summarize · analyze_sentiment · explain_code
          answer_question · compare_content
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM / Agent Brain | Groq `llama-3.1-8b-instant` (default, free) |
| LLM Alternative | Google Gemini `gemini-2.0-flash` (set `GEMINI_API_KEY`) |
| Agent Orchestration | LangGraph |
| Embeddings | `sentence-transformers` (local, no API cost) |
| Vector Store | FAISS (in-memory) |
| Image OCR | Tesseract via `pytesseract` (lightweight, ~50 MB) |
| Audio STT | Groq Whisper API `whisper-large-v3-turbo` (primary) |
| Audio STT Fallback | `faster-whisper` base model (CPU, local) |
| PDF Parsing | PyMuPDF (text-layer, no OCR overhead) |
| YouTube | `youtube-transcript-api` + oEmbed metadata fallback |
| Backend | FastAPI + Server-Sent Events (SSE) |
| Frontend | React 18 + Vite + Tailwind CSS |
| Deployment | Render (Docker) |

---

## Setup

### 1. Clone & configure environment

```bash
git clone <repo-url>
cd agentsmith-ai
cp .env.example .env
# Edit .env — add GROQ_API_KEY at minimum
```

Get a free Groq API key at [console.groq.com](https://console.groq.com).  
Get a free Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey) *(optional — only needed to switch the LLM to Gemini)*.

### 2. Run with Docker (recommended)

```bash
docker build -t agentsmith-ai .
docker run -p 8000:8000 --env-file .env agentsmith-ai
# Open http://localhost:8000
```

### 3. Run locally for development

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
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

## Deployment (Railway)

1. Push repo to GitHub
2. Create a new **Web Service** on [railway.com](https://railway.com)
3. Select **Docker** runtime, point to your repo root
4. Add the following environment variables in the Render dashboard:

| Variable | Value |
|---|---|
| `GROQ_API_KEY` | Your Groq API key |
| `GEMINI_API_KEY` | *(optional)* Your Gemini API key |

5. Deploy — Render builds and serves the full-stack Docker image

> **Note on free-tier memory:** Railway's free tier provides 512 MB RAM. Audio transcription routes through the **Groq Whisper API** to avoid loading local model weights (~150 MB), keeping the container safely within the memory limit.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ | — | Groq API key (LLM + Whisper transcription) |
| `GEMINI_API_KEY` | ✗ | — | Switches LLM to Gemini 2.0 Flash when set |
| `GROQ_MODEL` | ✗ | `llama-3.1-8b-instant` | Groq model to use |
| `GEMINI_MODEL` | ✗ | `gemini-2.0-flash` | Gemini model to use (if key is set) |
| `CORS_ORIGINS` | ✗ | `http://localhost:5173,...` | Comma-separated allowed CORS origins |
| `MAX_FILE_SIZE_MB` | ✗ | `50` | Max file upload size in MB |
| `WHISPER_MODEL` | ✗ | `base` | Local Whisper model size used as fallback (`tiny`/`base`/`small`) |

---

## Test Cases

| # | Input | Expected Output |
|---|---|---|
| TC1 | `lecture.mp3` + "Summarize" | Groq Whisper transcript → 1-line summary + 3 bullets + 5-sentence paragraph + metadata |
| TC2 | `meeting_notes.pdf` + "What are the action items?" | RAG retrieval → targeted answer |
| TC3 | Code screenshot + "Explain" | Tesseract OCR → language detection → explanation + complexity notes |
| TC4 | PDF containing a YouTube URL + "Summarize the video" | Extract PDF → detect URL → fetch transcript / metadata → summarize |
| TC5 | `lecture.mp3` + `report.pdf` + "Same topic?" | Transcribe + parse → compare content → comparative analysis |

---

## Evaluation Metrics

| Metric | Description |
|---|---|
| Task Completion Rate | Binary pass/fail per test case |
| Tool Selection Accuracy | Expected vs actual tools in the executed plan |
| End-to-End Latency | Time from request submission to `done` SSE event |
| Token Efficiency | Input + output tokens reported per run |
| Clarification Precision | Correctly asks / correctly skips clarification |

---

## Key Design Decisions

**Groq Whisper API over local model** — Running `faster-whisper base` locally requires ~150 MB of RAM on top of the application baseline, which exceeds Render's 512 MB free-tier limit and causes a 502 OOM crash. Routing through Groq's API eliminates this entirely while delivering higher-quality transcription (`whisper-large-v3-turbo`). The local model remains as a fallback for self-hosted deployments.

**Tesseract over EasyOCR** — EasyOCR requires ~500 MB of model weights at load time. Tesseract is a thin wrapper around a system binary (~50 MB total), making it the practical choice for memory-constrained containers.

**SSE over WebSockets** — Each agent run is a one-way stream of structured events (`extracted`, `plan`, `tool_start`, `tool_done`, `final`, `done`). SSE is simpler, stateless, and works through HTTP proxies without additional configuration.

**LangGraph over bare LangChain** — LangGraph provides explicit node/edge control over the agent loop, making it straightforward to add conditional branches (e.g., clarification halt) and to stream intermediate state to the client after each node completes.
