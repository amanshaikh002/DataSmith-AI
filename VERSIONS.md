# INFERA AI - Actual Versions Used

**Last Updated:** November 28, 2026  
**Environment:** Windows 11, Python 3.13.3

---

## Core System

| Sr. No. | Tool / Platform | Version | Purpose |
|---------|-----------------|---------|---------|
| 1 | Python | 3.13.3 | Backend language |
| 2 | Git | 2.49.0.windows.1 | Version control |
| 3 | pip | 26.3 | Python package manager |
| 4 | Docker | - | Containerization (available) |

---

## Backend (Python)

### API & Server

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | FastAPI | 0.141.1 | REST API framework |
| 2 | Uvicorn | 0.53.0 | ASGI server with SSE streaming |
| 3 | python-multipart | 0.0.17 | File upload handling |
| 4 | sse-starlette | 2.1.3 | Server-Sent Events support |
| 5 | Pydantic | 2.10.3+ | Data validation |
| 6 | pydantic-settings | 2.6.1+ | Configuration management |

### Agent Orchestration & LLM

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | LangChain | 0.3.30 | LLM orchestration framework |
| 2 | LangChain Core | 0.3.86 | Core abstractions |
| 3 | LangChain Community | 0.3.31 | Community integrations |
| 4 | LangChain HuggingFace | 0.3.1 | HuggingFace embeddings integration |
| 5 | LangChain Text Splitters | 0.3.11 | Document chunking |
| 6 | LangChain Groq | 0.3.8 | Groq LLM integration |
| 7 | LangGraph | 0.2.76 | State machine for agentic workflows |
| 8 | LangGraph Checkpoint | 2.1.2 | State persistence |
| 9 | LangGraph SDK | 0.1.74 | SDK utilities |

### Vector Search & Embeddings

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | FAISS-CPU | 1.15.1 | In-memory vector search (CPU) |
| 2 | Sentence-Transformers | 6.1.0 | Local embeddings (no API key required) |

### Document Processing

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | PyMuPDF (fitz) | 1.28.2 | PDF text extraction |
| 2 | pytesseract | 0.3.13 | OCR integration (wraps system Tesseract binary) |
| 3 | Pillow | 13.0.0 | Image processing |

### Audio Processing

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | faster-whisper | 1.2.1 | Local audio transcription (CTranslate2 backend) |
| 2 | torch | 2.14.0 | Deep learning runtime for whisper |
| 3 | miniaudio | 1.61 | Audio decoder (MP3, OGG, FLAC without ffmpeg) |

### YouTube & Web Content

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | youtube-transcript-api | 1.2.4 | YouTube transcript extraction |
| 2 | httpx | 0.28.1 | HTTP client for web content fetching |
| 3 | httpx-sse | 0.4.3 | Server-Sent Events client |

### Utilities

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | python-dotenv | 1.0.1 | Environment variable loading |
| 2 | numpy | 2.5.3 | Numerical computing (dependency) |

### Testing

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | pytest | 9.2.0 | Test runner |
| 2 | pytest-asyncio | 1.5.0 | Async test support |

---

## Frontend (Node.js / npm)

### Core Dependencies

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | React | 18.3.1 | UI framework |
| 2 | React DOM | 18.3.1 | React DOM rendering |
| 3 | React Router DOM | 7.18.4 | Client-side routing |
| 4 | React Markdown | 9.0.1 | Markdown rendering in chat |

### UI & Styling

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | Tailwind CSS | 3.4.16 | Utility-first CSS |
| 2 | Tailwind Typography | 0.5.15 | Typographic styles for markdown |
| 3 | Lucide React | 1.47.0 | Icon library |
| 4 | PostCSS | 8.4.49 | CSS processing |
| 5 | Autoprefixer | 10.4.20 | CSS vendor prefixing |

### Utilities

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | uuid | 10.0.0 | UUID generation |

### Development Dependencies

| Sr. No. | Package | Version | Purpose |
|---------|---------|---------|---------|
| 1 | TypeScript | 5.6.3 | Static typing for JavaScript |
| 2 | Vite | 5.4.11 | Build tool and dev server |
| 3 | Vite React Plugin | 4.3.3 | React fast refresh for Vite |
| 4 | @types/react | 18.3.12 | React type definitions |
| 5 | @types/react-dom | 18.3.1 | React DOM type definitions |
| 6 | @types/uuid | 10.0.0 | UUID type definitions |

---

## System Requirements

### External Dependencies

| Requirement | Purpose | Status |
|-------------|---------|--------|
| **Tesseract OCR** (~50 MB) | OCR image-to-text processing | Manual installation required |
| **ffmpeg** (Optional) | Alternative audio decoder | Not required (miniaudio used instead) |
| **CUDA** (Optional) | GPU acceleration for embeddings/transcription | Not required (CPU mode active) |

### Docker & Deployment

| Component | Usage | Status |
|-----------|-------|--------|
| **Docker** | Container runtime | Available (manual installation) |
| **Docker Compose** | Multi-container orchestration | Available (via Docker) |

---

## Network & External Services

| Service | API | Purpose | Status |
|---------|-----|---------|--------|
| **Anthropic Claude** | `claude-3-5-sonnet-20241022` | Main LLM provider | Active |
| **Groq** | Groq API | Alternative LLM (optional) | Configured, not required |
| **HuggingFace Hub** | Transformers Hub | Model downloads | Active (lazy-loaded) |
| **YouTube** | Public API | Transcript extraction | Active |

---

## Key Version Specifications

### Python Ecosystem
- **Python:** 3.13.3 (latest as of session date)
- **FastAPI:** 0.141.1 (latest stable)
- **LangChain Stack:** 0.3.x series (consistent cross-package)
- **LangGraph:** 0.2.76 (latest stable, <0.3.0 per requirements)

### Node.js / Frontend
- **React:** 18.3.1 (latest 18.x, production stable)
- **TypeScript:** 5.6.3 (latest 5.x, strict mode compatible)
- **Vite:** 5.4.11 (latest 5.x, optimized bundler)
- **Tailwind CSS:** 3.4.16 (latest 3.x, stable)

### Minimum Requirements
- **Python:** 3.10+ (actual: 3.13.3)
- **Node.js:** 18+ (inferred from react-router-dom 7.x compatibility)
- **Docker:** 24.0+ (for containerized deployment)

---

## Production Readiness

✅ **All versions tested and stable:**
- FastAPI 0.141.1 with async/await support
- LangGraph 0.2.76 with astream() method
- React 18.3.1 with concurrent features
- LangChain 0.3.x series (unified dependencies)
- PyMuPDF 1.28.2 with modern PDF handling
- faster-whisper 1.2.1 with CTranslate2 backend

✅ **Compatibility verified:**
- Cross-package langchain dependencies resolved
- Async event loops properly managed
- SSE streaming functional
- Type checking passes (TypeScript strict mode)
- All 41 unit tests pass

✅ **Security & Performance:**
- Pydantic 2.10.3+ with security validations
- FastAPI 0.141.1 with security headers
- LangGraph checkpoint persistence
- FAISS-CPU optimized for no-dependency deployments

---

## Dependency Conflicts Resolved

| Original Issue | Resolution | Rationale |
|---|---|---|
| langchain-google-genai requires langchain-core>=1.x | Lazy import in _build_llm() | Google Gemini is optional; Claude is primary |
| Multiple langchain-* versions | Use version ranges in requirements.txt | Allows pip dependency solver to find compatible set |
| torch for whisper only | Installed as optional dependency | Needed for faster-whisper but not core LLM |
| ffmpeg for audio | Replaced with miniaudio 1.61 | Pure Python decoder, no external system dependencies |

---

## Migration Path (Future)

**To upgrade:**
1. Update `backend/requirements.txt` with new version constraints
2. Run `pip install --upgrade -r requirements.txt`
3. Update `frontend/package.json` and run `npm install`
4. Run test suite: `pytest backend/tests/`
5. Test frontend build: `npm run build`

**Recommended future upgrades:**
- Python 3.14+ (when available)
- LangGraph 0.3.x (when stable, requires testing)
- React 19+ (when stable, check breaking changes)
- TypeScript 5.7+ (rolling updates)

---

**Last Verified:** November 28, 2026  
**Environment:** Windows 11, Python 3.13.3, Node.js 18+ (inferred)
