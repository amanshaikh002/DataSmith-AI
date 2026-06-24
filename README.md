# Data-Smith AI

A deployed, agentic application that accepts **Text, Images, PDFs, and Audio** simultaneously — extracts content, understands your goal, and autonomously executes multi-step tasks using a **LangGraph** agent backed by **Gemini 1.5 Flash**.

---

## Architecture

```
Browser (React + Vite)
    │  multipart/form-data (text + files[])
    │  ← SSE stream (events)
    ▼
FastAPI  /api/chat
    │
    ├── Input Pipeline (local, no API cost)
    │     .jpg/.png  → EasyOCR
    │     .pdf       → PyMuPDF  →  EasyOCR fallback (scanned)
    │     .mp3/.wav  → OpenAI Whisper (local)
    │
    ├── RAG Pipeline
    │     text chunks  → Gemini embedding-001  → FAISS (in-memory)
    │     user query   → similarity_search(k=5)
    │
    ├── LangGraph Agent
    │     extract_inputs → build_rag_index → detect_intent
    │       → [clarification?] ask_followup  (halt)
    │       → plan_tools → estimate_cost → rag_retrieve → execute_tools → synthesize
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
| LLM / Agent Brain | Gemini 1.5 Flash (free tier) |
| Agent Orchestration | LangGraph |
| Embeddings | Gemini embedding-001 |
| Vector Store | FAISS (in-memory) |
| Image OCR | EasyOCR (local) |
| Audio STT | OpenAI Whisper (local, CPU) |
| PDF Parsing | PyMuPDF + EasyOCR fallback |
| YouTube | youtube-transcript-api |
| Backend | FastAPI + SSE streaming |
| Frontend | React + Vite + Tailwind CSS |
| Deployment | Render (Docker) |

---

## Setup

### 1. Clone & configure environment

```bash
git clone <repo-url>
cd data-smith-ai
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

Get a free Gemini API key at [aistudio.google.com](https://aistudio.google.com/app/apikey).

### 2. Run with Docker (recommended)

```bash
docker build -t data-smith-ai .
docker run -p 8000:8000 --env-file .env data-smith-ai
# Open http://localhost:8000
```

### 3. Run locally for development

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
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

## Deployment (Render)

1. Push repo to GitHub
2. Create a new **Web Service** on [render.com](https://render.com)
3. Select **Docker** runtime, point to your repo
4. Set environment variable `GEMINI_API_KEY` in the Render dashboard
5. Deploy — the `render.yaml` file handles all other config

---

## Test Cases

| # | Input | Expected |
|---|---|---|
| TC1 | `lecture.mp3` (5 min) | Transcript + 1-line summary + 3 bullets + 5-sentence summary + duration |
| TC2 | `meeting_notes.pdf` + "What are the action items?" | RAG-retrieved action items only |
| TC3 | Code screenshot + "Explain" | OCR → language detection → explanation + bugs + complexity |
| TC4 | PDF with YouTube URL + "Summarize the YT video" | extract → detect URL → fetch transcript → summarize (zero prompting) |
| TC5 | `lecture.mp3` + `report.pdf` + "Same topic?" | Transcribe + parse → compare → comparative analysis |

---

## Evaluation Metrics

| Metric | Description |
|---|---|
| Task Completion Rate | Binary pass/fail per test case |
| Tool Selection Accuracy | Expected vs actual tools fired |
| End-to-End Latency | Time from request to `done` SSE event |
| Token Efficiency | Tokens used per run (shown in UI) |
| Follow-up Precision | Correctly asks / does not ask for clarification |

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | ✅ | — | Gemini API key |
| `CORS_ORIGINS` | ✗ | `http://localhost:5173,...` | Allowed CORS origins (comma-separated) |
| `MAX_FILE_SIZE_MB` | ✗ | `50` | Max file upload size |
| `WHISPER_MODEL` | ✗ | `base` | Whisper model size: `tiny`/`base`/`small`/`medium` |
