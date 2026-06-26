import json
import re
import time
from typing import Any, Dict

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..tools.extractor import ocr_image, extract_pdf, transcribe_audio
from ..rag.pipeline import build_index, retrieve
from .state import AgentState

def _build_llm():
    if settings.use_gemini:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.2,
        )
    return ChatGroq(
        model=settings.groq_model,
        groq_api_key=settings.groq_api_key,
        temperature=0.2,
    )

_llm = None

def _get_llm():
    global _llm
    if _llm is None:
        _llm = _build_llm()
    return _llm

YOUTUBE_RE = re.compile(
    r"(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_\-]{11})"
)

INTENT_SYSTEM = """You are a precise intent classifier for a multi-modal AI agent.

Return ONLY valid JSON with this exact schema (no markdown, no code fences):
{
  "intent": "<one of: summarize | sentiment | explain_code | answer_question | compare_content | transcribe | extract_only>",
  "confidence": <float 0.0–1.0 — your confidence in the intent classification>,
  "ambiguity_type": "<one of: CLEAR | EMPTY | FILE_NO_TASK | MULTI_INTENT | SCOPE_UNCLEAR>",
  "needs_clarification": <true | false>,
  "clarification_question": "<short specific question — ONLY set when needs_clarification is true>",
  "plan": ["<tool1>", "<tool2>", ...],
  "detected_urls": ["<url1>", ...]
}

═══════════════════════════════════════════
AMBIGUITY TAXONOMY — classify into exactly one type:
═══════════════════════════════════════════
• CLEAR        — intent is unambiguous; proceed confidently
• EMPTY        — no query AND no files provided at all
• FILE_NO_TASK — file(s) uploaded but zero instruction given (no query text at all)
• MULTI_INTENT — 2+ tasks are equally plausible from the query (e.g. "analyze this" could be summarize OR sentiment OR explain)
• SCOPE_UNCLEAR— intent is clear but the scope/target is missing (e.g. "compare" but no indication of what aspect)

═══════════════════════════════════════════
CLARIFICATION RULES — ask ONLY when truly needed:
═══════════════════════════════════════════
Set needs_clarification=true ONLY for these exact cases:
  1. ambiguity_type == EMPTY → ask "What would you like help with?"
  2. ambiguity_type == FILE_NO_TASK → ask "What should I do with this [file type]? (e.g. summarize, extract text, answer questions)"
  3. ambiguity_type == MULTI_INTENT AND confidence < 0.55 → ask a short clarifying question listing the 2 options
  4. ambiguity_type == SCOPE_UNCLEAR AND confidence < 0.60 → ask what specific aspect to focus on

NEVER ask clarification when:
  • Any question word present (what/how/why/who/where/when/which/can/could/should/is/are/does)
  • Query contains an explicit action verb (summarize/explain/analyze/extract/transcribe/compare/translate/rewrite/describe/list)
  • Query length ≥ 4 words
  • File uploaded AND any non-empty query exists (even 1 word)
  • Query is a single command word: "Summarize", "Explain", "Translate", "Describe" → CLEAR

═══════════════════════════════════════════
MINIMUM VIABLE TOOL SEQUENCE (MVT):
═══════════════════════════════════════════
Include ONLY tools that are necessary. Never add redundant tools.
Available tools: extract_text, fetch_youtube_transcript, fetch_url, summarize, analyze_sentiment, explain_code, answer_question, compare_content

MVT patterns (use the shortest sequence that answers the query):
  • Image + any question           → ["extract_text", "answer_question"]          (2)
  • Image + "describe/what is"     → ["extract_text", "answer_question"]          (2)
  • PDF + "summarize"              → ["extract_text", "summarize"]                (2)
  • PDF + specific question        → ["extract_text", "answer_question"]          (2)
  • Audio only (no query)          → ["extract_text"]                             (1 — transcription IS the result)
  • Audio + "summarize"            → ["extract_text", "summarize"]                (2)
  • Code image/text + "explain"    → ["extract_text", "explain_code"]            (2)
  • Text query + "sentiment"       → ["analyze_sentiment"]                        (1 — no files)
  • URL in query + "summarize"     → ["fetch_url", "summarize"]                   (2)
  • YouTube URL detected           → ["extract_text" (if file), "fetch_youtube_transcript", "summarize"] (2–3)
  • 2+ files + "compare"           → ["extract_text", "compare_content"]          (2)
  • Plain text Q&A (no files)      → ["answer_question"]                          (1)

RULES:
  1. Always include "extract_text" FIRST if ANY files were uploaded.
  2. Add "fetch_youtube_transcript" only when a YouTube URL is detected.
  3. "explain_code" already detects bugs and complexity — never add a separate "summarize" after it.
  4. Max 3 tools for single-task; max 4 tools for cross-input chains (e.g. PDF→YT URL→summarize).
  5. "answer_question" and "summarize" are MUTUALLY EXCLUSIVE — pick the one that fits the query.
  6. Return ONLY valid JSON — no markdown, no explanation text.
"""


def _event(state: AgentState, type_: str, **data) -> None:
    state["events"].append({"type": type_, **data})


def extract_inputs_node(state: AgentState) -> AgentState:
    """
    OCR images, parse PDFs, transcribe audio for all uploaded files.
    Always emits an 'extracted' SSE event per file — even on failure or silence.
    Audio returns a rich dict; others return plain text.
    """
    extracted: Dict[str, str] = {}
    audio_metadata: Dict[str, Any] = {}   # {filename: transcription metadata dict}

    for filename, file_bytes in state.get("raw_files", {}).items():
        ftype = state["file_types"].get(filename, "text")
        t0 = time.time()
        text = ""
        event_extra: Dict[str, Any] = {}

        try:
            if ftype == "image":
                text = ocr_image(file_bytes)

            elif ftype == "pdf":
                text = extract_pdf(file_bytes)

            elif ftype == "audio":
                meta = transcribe_audio(file_bytes, filename)   # always returns dict
                text = meta.get("text", "")
                audio_metadata[filename] = meta
                event_extra = {
                    "language":   meta.get("language", "unknown"),
                    "duration_s": meta.get("duration_s", 0),
                    "confidence": meta.get("confidence", 0.0),
                    "vad":        meta.get("vad", "unknown"),
                    "word_count": meta.get("word_count", 0),
                }
                # If silence or error, still produce a descriptive placeholder
                if not text:
                    vad = meta.get("vad", "unknown")
                    if vad == "silence":
                        text = "[Audio contains silence — no speech detected]"
                    elif "error" in vad:
                        text = f"[Audio extraction error: {meta.get('error', 'unknown')}]"
                    else:
                        text = "[Audio transcription produced no text]"

            else:
                text = file_bytes.decode("utf-8", errors="replace")

        except Exception as exc:
            text = f"[Extraction failed: {exc}]"
            _event(state, "error", message=f"Could not extract {filename}: {exc}", recoverable=True)

        duration_ms = round((time.time() - t0) * 1000)
        extracted[filename] = text

        # Always emit extracted event — guaranteed regardless of outcome
        _event(state, "extracted",
               file=filename,
               text=text[:500],
               file_type=ftype,
               duration_ms=duration_ms,
               **event_extra)

    state["extracted_texts"] = extracted

    # Store audio metadata for downstream nodes
    if audio_metadata:
        state.setdefault("_audio_metadata", {}).update(audio_metadata)   # type: ignore[attr-defined]

    # Detect YouTube URLs across all extracted text + user query
    combined = state.get("user_query", "") + " " + " ".join(extracted.values())
    urls = [m.group(0) for m in YOUTUBE_RE.finditer(combined)]
    state["detected_urls"] = list(set(urls))
    return state


def build_rag_index_node(state: AgentState) -> AgentState:
    """Chunk and index all extracted texts into an in-memory FAISS index."""
    texts = state.get("extracted_texts", {})
    if texts:
        combined = "\n\n".join(f"[{fn}]\n{txt}" for fn, txt in texts.items())
        state["_rag_index"] = build_index(combined)
    return state


# Heuristic signals that always mean "intent is clear — never ask for clarification"
_QUESTION_WORDS = re.compile(
    r"\b(what|how|why|who|where|when|which|can|could|should|is|are|does|do|will|would|explain|summarize|describe|analyze|list|compare|translate|rewrite|extract|transcribe|tell|show|give|find)\b",
    re.IGNORECASE,
)
_ACTION_VERBS = re.compile(
    r"\b(summarize|explain|analyze|extract|transcribe|compare|translate|rewrite|describe|list|identify|check|review|parse|read|find|highlight)\b",
    re.IGNORECASE,
)


def _heuristic_is_clear(query: str, has_files: bool) -> bool:
    """Return True when heuristics guarantee no clarification is needed."""
    q = query.strip()
    if not q:
        return False
    # Any question word or action verb → clear
    if _QUESTION_WORDS.search(q) or _ACTION_VERBS.search(q):
        return True
    # ≥4 words with files → clear
    if has_files and len(q.split()) >= 4:
        return True
    # Single command word (≥3 chars) + files → clear
    if has_files and len(q.split()) == 1 and len(q) >= 3:
        return True
    return False


def detect_intent_node(state: AgentState) -> AgentState:
    """Classify intent, ambiguity type, confidence; produce minimum viable tool plan."""
    query = state.get("user_query", "").strip()
    has_files = bool(state.get("raw_files"))
    extracted_summary = "\n".join(
        f"[{fn}] ({state['file_types'].get(fn,'?')}): {txt[:400]}..."
        for fn, txt in state.get("extracted_texts", {}).items()
    )

    user_msg = (
        f"Files uploaded: {list(state.get('raw_files', {}).keys()) or 'none'}\n"
        f"User query: \"{query or '(empty)'}\"\n\n"
        f"Extracted content preview:\n{extracted_summary or '(none)'}"
    )
    if state.get("detected_urls"):
        user_msg += f"\n\nDetected YouTube/URLs: {', '.join(state['detected_urls'])}"

    response = _get_llm().invoke([SystemMessage(content=INTENT_SYSTEM), HumanMessage(content=user_msg)])
    try:
        parsed = json.loads(response.content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*?\}", response.content, re.DOTALL)
        parsed = json.loads(match.group(0)) if match else {}

    # Pull out structured fields
    intent      = parsed.get("intent", "answer_question")
    confidence  = float(parsed.get("confidence", 0.8))
    ambiguity   = parsed.get("ambiguity_type", "CLEAR")
    needs_clar  = bool(parsed.get("needs_clarification", False))
    clar_q      = parsed.get("clarification_question", "")
    plan        = parsed.get("plan", ["answer_question"])

    # ── Heuristic override: never ask if signals are unambiguously clear ──
    if _heuristic_is_clear(query, has_files):
        needs_clar = False
        ambiguity  = "CLEAR"
        confidence = max(confidence, 0.75)

    # ── Safety: force clarification for genuine edge cases ──
    if not query and not has_files:
        needs_clar = True
        ambiguity  = "EMPTY"
        clar_q     = "What would you like help with? You can type a question or attach a file."

    # ── Ensure extract_text is first when files present ──
    if has_files and plan and plan[0] != "extract_text":
        plan = ["extract_text"] + [t for t in plan if t != "extract_text"]

    # ── Enforce MVT cap ──
    max_tools = 4 if len(state.get("raw_files", {})) > 1 else 3
    plan = plan[:max_tools]

    state["intent"]              = intent
    state["intent_confidence"]   = confidence
    state["ambiguity_type"]      = ambiguity
    state["needs_clarification"] = needs_clar
    state["clarification_question"] = clar_q
    state["plan"]                = plan

    # Merge URLs
    llm_urls = parsed.get("detected_urls", [])
    state["detected_urls"] = list(set(state.get("detected_urls", []) + llm_urls))

    _event(state, "plan", steps=plan)
    return state


def ask_followup_node(state: AgentState) -> AgentState:
    """Emit a follow-up question and halt the graph."""
    _event(state, "followup", question=state.get("clarification_question", "Could you clarify what you'd like me to do?"))
    state["final_response"] = ""
    return state


_SUMMARIZE_WORDS = re.compile(r"\b(summarize|summarise|summary|summari[sz]ation|overview|recap)\b", re.IGNORECASE)


def plan_tools_node(state: AgentState) -> AgentState:
    """Validate MVT plan, estimate cost, emit cost event."""
    plan   = state.get("plan", [])
    intent = state.get("intent", "")
    query  = state.get("user_query", "")
    file_types = state.get("file_types", {})

    # ── Heuristic override: if user explicitly asks to summarize + has any file,
    #    always include summarize — even if audio is silent or transcription failed.
    has_files = bool(file_types)
    if has_files and _SUMMARIZE_WORDS.search(query) and "summarize" not in plan:
        if "extract_text" in plan:
            plan.insert(plan.index("extract_text") + 1, "summarize")
        else:
            plan.append("summarize")

    # ── MVT deduplication: remove consecutive duplicates ──
    seen: list = []
    for t in plan:
        if not seen or seen[-1] != t:
            seen.append(t)
    state["plan"] = seen

    # ── MVT mutual-exclusion: answer_question vs summarize ──
    if "answer_question" in seen and "summarize" in seen:
        # Keep the one that matches intent
        if intent == "summarize":
            state["plan"] = [t for t in seen if t != "answer_question"]
        else:
            state["plan"] = [t for t in seen if t != "summarize"]

    # ── Cost estimate ──
    all_text = state.get("user_query", "") + " ".join(state.get("extracted_texts", {}).values())
    estimated_input_tokens  = max(len(all_text) // 4, 50)
    estimated_output_tokens = 450
    state["tokens_input"]  = estimated_input_tokens
    state["tokens_output"] = estimated_output_tokens
    _event(
        state, "cost",
        tokens=estimated_input_tokens + estimated_output_tokens,
        estimate=f"Free tier ({settings.active_model})",
    )
    return state


def rag_retrieve_node(state: AgentState) -> AgentState:
    """Retrieve relevant chunks from the FAISS index for the user query."""
    index = state.get("_rag_index")
    if index and state.get("user_query"):
        chunks = retrieve(index, state["user_query"], k=5)
        state["rag_context"] = "\n\n".join(chunks)
    else:
        state["rag_context"] = ""
    return state


def execute_tools_node(state: AgentState) -> AgentState:
    """Execute each tool in the plan sequentially, emit SSE events."""
    from ..tools.registry import run_tool

    results: Dict[str, Any] = {}
    for tool_name in state.get("plan", []):
        _event(state, "tool_start", tool=tool_name)
        t0 = time.time()
        try:
            result = run_tool(tool_name, state)
            duration = round((time.time() - t0) * 1000)
            results[tool_name] = result
            preview = str(result)[:200] if result else ""
            _event(state, "tool_done", tool=tool_name, result_preview=preview, duration_ms=duration)
        except Exception as exc:
            duration = round((time.time() - t0) * 1000)
            results[tool_name] = {"error": str(exc)}
            _event(state, "error", message=f"Tool {tool_name} failed: {exc}", recoverable=True)
            _event(state, "tool_done", tool=tool_name, result_preview=f"Error: {exc}", duration_ms=duration)

    state["tool_results"] = results
    return state


def synthesize_node(state: AgentState) -> AgentState:
    """Combine all tool results into a final text response."""
    tool_results = state.get("tool_results", {})
    rag_context  = state.get("rag_context", "")
    extracted    = state.get("extracted_texts", {})
    audio_meta   = state.get("_audio_metadata", {})   # type: ignore[attr-defined]
    file_types   = state.get("file_types", {})

    # ── Check if audio was the primary input ─────────────────────────────────
    audio_files = [fn for fn, ft in file_types.items() if ft == "audio"]
    has_audio   = bool(audio_files)

    context_parts = []

    # ── Audio transcript section (rich metadata) ──────────────────────────────
    if has_audio and audio_meta:
        for fn in audio_files:
            meta = audio_meta.get(fn, {})
            transcript_text = extracted.get(fn, "")
            is_real_transcript = meta.get("vad") == "speech" and meta.get("word_count", 0) > 0

            audio_section = f"### Audio Transcription: {fn}\n"
            audio_section += f"- Duration: {meta.get('duration_s', '?')}s\n"
            audio_section += f"- Language detected: {meta.get('language', 'unknown').upper()}\n"
            audio_section += f"- Confidence: {int(meta.get('confidence', 0) * 100)}%\n"
            audio_section += f"- VAD status: {meta.get('vad', 'unknown')}\n"
            audio_section += f"- Words transcribed: {meta.get('word_count', 0)}\n"

            if is_real_transcript:
                audio_section += f"\nFull transcript:\n{transcript_text}\n"
                # Include first few timestamped segments
                segs = meta.get("segments", [])[:5]
                if segs:
                    audio_section += "\nFirst segments (with timestamps):\n"
                    for s in segs:
                        audio_section += f"  [{s['start']:.1f}s → {s['end']:.1f}s] {s['text']} (conf: {s['confidence']})\n"
            else:
                audio_section += f"\nTranscript: {transcript_text}\n"

            context_parts.append(audio_section)

    # ── Other extracted content ───────────────────────────────────────────────
    non_audio_extracted = {fn: txt for fn, txt in extracted.items() if file_types.get(fn) != "audio"}
    if non_audio_extracted:
        context_parts.append(
            "### Extracted Content\n" +
            "\n".join(f"[{fn}]: {txt[:1000]}" for fn, txt in non_audio_extracted.items())
        )

    if rag_context:
        context_parts.append(f"### Relevant Document Sections\n{rag_context}")

    if tool_results:
        context_parts.append("### Tool Results\n" + json.dumps(tool_results, indent=2))

    # ── Build synthesis prompt ────────────────────────────────────────────────
    if has_audio and audio_meta:
        first_meta = next(iter(audio_meta.values()), {})
        vad = first_meta.get("vad", "unknown")
        any_real = any(
            m.get("vad") == "speech" and m.get("word_count", 0) > 0
            for m in audio_meta.values()
        )
        has_error = any("error" in m.get("vad", "") for m in audio_meta.values())

        if any_real:
            task_instruction = (
                "The user uploaded an audio file that has been transcribed. "
                "Provide:\n"
                "1. A **1-sentence summary** of the audio content\n"
                "2. **3 key points** from the transcript (as bullet list)\n"
                "3. A **5-sentence detailed summary** paragraph\n"
                "4. A **Transcript Details** section showing: language, duration, confidence, word count\n"
                "Use markdown. Be specific about the audio content."
            )
        elif has_error:
            err_msg = first_meta.get("error", "Unknown error")
            task_instruction = (
                f"The audio file could not be decoded. Error: {err_msg}\n"
                "Tell the user their audio file could not be processed. "
                "Explain that the system uses Whisper (ffmpeg-based) for audio transcription. "
                "Suggest they check: (1) the file is a valid audio format (MP3, WAV, M4A, OGG), "
                "(2) the file is not corrupted, (3) the file has audible content. "
                "Show any available audio metadata. Do NOT mention internal error details verbatim."
            )
        else:
            task_instruction = (
                "The audio transcription produced no speech. "
                "Explain clearly that the audio appears to be silent or contains no recognizable speech. "
                "Show the audio metadata (duration, VAD status). "
                "Suggest the user verify the audio file has audible speech."
            )
    else:
        # Check if YouTube transcript result used metadata fallback
        # run_tool returns {url: result_dict}; unwrap the first entry
        yt_results = tool_results.get("fetch_youtube_transcript", {})
        first_yt  = next(iter(yt_results.values()), {}) if yt_results else {}
        yt_source = first_yt.get("source", "")
        yt_error  = first_yt.get("error", "")

        if yt_error and not first_yt.get("transcript"):
            task_instruction = (
                "The YouTube transcript could not be fetched (server IP is likely blocked by YouTube). "
                "Tell the user the transcript is unavailable from this server, and summarize any other "
                "content that was extracted (e.g. the PDF text). Do NOT ask the user to paste content manually."
            )
        elif yt_source == "page_metadata":
            task_instruction = (
                "The full YouTube transcript was unavailable, but video metadata (title, creator, description) "
                "was retrieved and is in the Tool Results above. "
                "Summarize that metadata clearly:\n"
                "1. A **1-sentence summary** based on the title and description\n"
                "2. **3 key points** inferred from the description\n"
                "3. A **5-sentence paragraph** expanding on what the video appears to cover\n"
                "Note at the end: '*(Summary based on video metadata — full transcript unavailable from this server)*'"
            )
        else:
            task_instruction = (
                "Based on all the above, provide a clear, well-formatted text response to the user's query. "
                "Use markdown formatting where helpful (bullets, bold, headers). "
                "If summarizing: include 1-line summary, 3 bullet points, 5-sentence paragraph."
            )

    synthesis_prompt = f"""User query: {state.get('user_query', '')}

{chr(10).join(context_parts)}

TASK: {task_instruction}
"""
    response = _get_llm().invoke([HumanMessage(content=synthesis_prompt)])
    state["final_response"] = response.content
    _event(state, "final", content=response.content)
    _event(state, "done")
    return state
