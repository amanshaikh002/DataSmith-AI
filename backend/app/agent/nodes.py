import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..tools.extractor import ocr_image, extract_pdf, transcribe_audio
from ..tools.tasks import fuse_modalities, is_rate_limit_error
from ..llm_client import invoke_llm, get_request_usage_tracker
from ..rag.pipeline import build_index, retrieve
from .state import AgentState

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


def _record_stage_timing(
    state: AgentState,
    stage_name: str,
    t0: float,
    start_ts: str,
    status: str = "done",
    error_category: str | None = None,
) -> None:
    timings = state.setdefault("stage_timings", {})
    timings[stage_name] = {
        "start_timestamp": start_ts,
        "end_timestamp": datetime.now(timezone.utc).isoformat(),
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "status": status,
        "error_category": error_category,
    }


def _inc_rate_limit_error(state: AgentState) -> None:
    timings = state.setdefault("stage_timings", {})
    timings["_rate_limit_errors"] = int(timings.get("_rate_limit_errors", 0)) + 1


def extract_inputs_node(state: AgentState) -> AgentState:
    """
    OCR images, parse PDFs, transcribe audio for all uploaded files.
    Always emits an 'extracted' SSE event per file and tracks per-file
    modality_progress / modality_statuses — isolating partial failures.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("extract_inputs", metadata={"file_count": len(state.get("raw_files", {}))})
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        extracted: Dict[str, str] = {}
        audio_metadata: Dict[str, Any] = {}   # {filename: transcription metadata dict}
        modality_statuses: Dict[str, Any] = {}

        for filename, file_bytes in state.get("raw_files", {}).items():
            ftype = state["file_types"].get(filename, "text")
            t0 = time.time()
            text = ""
            event_extra: Dict[str, Any] = {}
            status = "done"
            err_msg: str | None = None

            _event(state, "modality_progress", file=filename, file_type=ftype, status="processing")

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
                    vad = meta.get("vad", "unknown")
                    if "error" in vad:
                        status = "error"
                        err_msg = str(meta.get("error", "Audio extraction error"))
                        if not text:
                            text = f"[Audio extraction error: {err_msg}]"
                    elif not text:
                        if vad == "silence":
                            text = "[Audio contains silence — no speech detected]"
                        else:
                            text = "[Audio transcription produced no text]"

                else:
                    text = file_bytes.decode("utf-8", errors="replace")

            except Exception as exc:
                status = "error"
                err_msg = str(exc)
                text = f"[Extraction failed: {exc}]"
                _event(state, "error", message=f"Could not extract {filename}: {exc}", recoverable=True)

            duration_ms = round((time.time() - t0) * 1000)
            extracted[filename] = text
            modality_statuses[filename] = {
                "file_type": ftype,
                "status": status,
                "duration_ms": duration_ms,
                "error": err_msg,
                "chars": len(text) if status == "done" else 0,
            }

            _event(
                state,
                "modality_progress",
                file=filename,
                file_type=ftype,
                status=status,
                duration_ms=duration_ms,
                **({"error": err_msg} if err_msg else {}),
            )

            # Always emit extracted event — guaranteed regardless of outcome
            _event(state, "extracted",
                   file=filename,
                   text=text[:500],
                   file_type=ftype,
                   duration_ms=duration_ms,
                   **event_extra)

        state["extracted_texts"] = extracted
        state["modality_statuses"] = modality_statuses

        # Store audio metadata for downstream nodes
        if audio_metadata:
            state.setdefault("_audio_metadata", {}).update(audio_metadata)   # type: ignore[attr-defined]

        # Detect YouTube URLs across all extracted text + user query
        combined = state.get("user_query", "") + " " + " ".join(extracted.values())
        urls = [m.group(0) for m in YOUTUBE_RE.finditer(combined)]
        state["detected_urls"] = list(set(urls))
        has_err = any(st.get("status") == "error" for st in modality_statuses.values())
        has_ok = any(st.get("status") == "done" for st in modality_statuses.values())
        stage_status = "partial" if (has_err and has_ok) else ("error" if has_err else "done")
        _record_stage_timing(state, "extract_inputs", t_stage, ts_start, status=stage_status)
        
        if logger:
            logger.log_node_completed(
                "extract_inputs",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"files_extracted": len(extracted), "status": stage_status},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("extract_inputs", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


def build_rag_index_node(state: AgentState) -> AgentState:
    """Chunk and index valid extracted texts into an in-memory FAISS index."""
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("build_rag_index")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        texts = state.get("extracted_texts", {})
        statuses = state.get("modality_statuses", {})
        valid_texts = {
            fn: txt for fn, txt in texts.items()
            if statuses.get(fn, {}).get("status", "done") != "error" and txt.strip()
        }
        if valid_texts:
            combined = "\n\n".join(f"[{fn}]\n{txt}" for fn, txt in valid_texts.items())
            state["_rag_index"] = build_index(combined)
        
        status = "done" if valid_texts else "skipped"
        _record_stage_timing(state, "build_rag_index", t_stage, ts_start, status=status)
        
        if logger:
            logger.log_node_completed(
                "build_rag_index",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"valid_texts_count": len(valid_texts), "status": status},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("build_rag_index", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise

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
    """
    Use LLM to classify user intent based on query and detected files.
    Returns ambiguity assessment and minimal viable tool sequence.
    """
    from datetime import datetime, timezone
    from ..tracing import get_trace_context, get_event_logger
    from ..tracing.instrumentation import ExecutionTimer
    
    t_stage = time.time()
    ts_start = datetime.now(timezone.utc).isoformat()
    
    # Initialize tracing
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    if logger:
        logger.log_node_started("detect_intent", metadata={"start_time": ts_start})
    
    try:
        with ExecutionTimer("detect_intent_node") as timer:
            query = state.get("user_query", "")
            has_files = bool(state.get("raw_files"))
            detected_urls = state.get("detected_urls", [])
            
            # Build the input summary (safe)
            input_summary = f"query={len(query)}chars files={int(has_files)} urls={len(detected_urls)}"
            
            msgs = [
                SystemMessage(content=INTENT_SYSTEM),
                HumanMessage(content=f"{query}\n\nFiles: {list(state.get('raw_files', {}).keys())}"),
            ]
            response = invoke_llm(msgs, max_tokens=600, stage="detect_intent")
            
            # Parse response
            try:
                result_json = json.loads(response.content)
            except json.JSONDecodeError as e:
                log.warning(f"Intent detection JSON parse error: {e}; using default")
                result_json = {
                    "intent": "answer_question",
                    "confidence": 0.5,
                    "ambiguity_type": "SCOPE_UNCLEAR",
                    "needs_clarification": False,
                    "plan": ["extract_text"] if has_files else [],
                    "detected_urls": detected_urls,
                }
            
            # Store state
            state["intent"] = result_json.get("intent", "")
            state["intent_confidence"] = float(result_json.get("confidence", 0.5))
            state["ambiguity_type"] = result_json.get("ambiguity_type", "SCOPE_UNCLEAR")
            state["needs_clarification"] = bool(result_json.get("needs_clarification", False))
            state["clarification_question"] = result_json.get("clarification_question", "")
            state["plan"] = result_json.get("plan", [])
            state["detected_urls"] = result_json.get("detected_urls", detected_urls)
            
            # Emit event
            _event(state, "plan", steps=state["plan"])
            
            # Log completion
            duration_ms = timer.duration_ms
            output_summary = f"intent={state['intent']} confidence={state['intent_confidence']:.2f} needs_clarification={state['needs_clarification']}"
            
            if logger:
                logger.log_node_completed(
                    "detect_intent",
                    duration_ms=duration_ms,
                    metadata={
                        "input_summary": input_summary,
                        "output_summary": output_summary,
                        "intent": state["intent"],
                        "confidence": state["intent_confidence"],
                    },
                )
            
            _record_stage_timing(state, "detect_intent", t_stage, ts_start, status="done")
            return state
    
    except Exception as e:
        duration_ms = round((time.time() - t_stage) * 1000, 2)
        log.error(f"detect_intent_node error: {e}")
        
        if logger:
            logger.log_node_failed(
                "detect_intent",
                duration_ms=duration_ms,
                error_message=str(e),
            )
        
        _record_stage_timing(state, "detect_intent", t_stage, ts_start, status="error", error_category="intent_detection")
        raise
    return state


def ask_followup_node(state: AgentState) -> AgentState:
    """Emit a follow-up question and halt the graph."""
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("ask_followup")
    
    try:
        _event(state, "followup", question=state.get("clarification_question", "Could you clarify what you'd like me to do?"))
        state["final_response"] = ""
        
        if logger:
            logger.log_node_completed(
                "ask_followup",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"clarification_question": state.get("clarification_question", "")[:100]},
            )
        
        return state
    except Exception as e:
        if logger:
            logger.log_node_failed("ask_followup", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


_SUMMARIZE_WORDS = re.compile(r"\b(summarize|summarise|summary|summari[sz]ation|overview|recap)\b", re.IGNORECASE)


def plan_tools_node(state: AgentState) -> AgentState:
    """Validate MVT plan, estimate cost, emit cost event."""
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("plan_tools")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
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
        _record_stage_timing(state, "plan_tools", t_stage, ts_start)
        
        if logger:
            logger.log_node_completed(
                "plan_tools",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"plan": state["plan"], "intent": intent},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("plan_tools", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


def rag_retrieve_node(state: AgentState) -> AgentState:
    """Retrieve relevant chunks from the FAISS index for the user query."""
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("rag_retrieve")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        index = state.get("_rag_index")
        if index and state.get("user_query"):
            chunks = retrieve(index, state["user_query"], k=5)
            state["rag_context"] = "\n\n".join(chunks)
            _record_stage_timing(state, "rag_retrieve", t_stage, ts_start, status="done")
            
            if logger:
                logger.log_node_completed(
                    "rag_retrieve",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    metadata={"chunks_retrieved": len(chunks)},
                )
        else:
            state["rag_context"] = ""
            _record_stage_timing(state, "rag_retrieve", t_stage, ts_start, status="skipped")
            
            if logger:
                logger.log_node_completed(
                    "rag_retrieve",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    metadata={"status": "skipped"},
                )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("rag_retrieve", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


def execute_tools_node(state: AgentState) -> AgentState:
    """Execute each tool in the plan sequentially, emit SSE events."""
    from ..tools.registry import run_tool
    from ..tracing import get_trace_context, get_event_logger

    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("execute_tools", metadata={"plan": state.get("plan", [])})
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        results: Dict[str, Any] = {}
        tool_records = state.setdefault("stage_timings", {}).setdefault("_tools", [])
        
        for tool_name in state.get("plan", []):
            _event(state, "tool_start", tool=tool_name)
            
            if logger:
                logger.log_tool_started(tool_name)
            
            t0 = time.time()
            try:
                result = run_tool(tool_name, state)
                duration = round((time.time() - t0) * 1000)
                results[tool_name] = result
                preview = str(result)[:200] if result else ""
                tool_records.append({"tool_name": tool_name, "duration_ms": duration, "status": "done"})
                _event(state, "tool_done", tool=tool_name, result_preview=preview, duration_ms=duration)
                
                if logger:
                    logger.log_tool_completed(tool_name, duration_ms=duration, metadata={"preview": preview[:100]})
            
            except Exception as exc:
                duration = round((time.time() - t0) * 1000)
                results[tool_name] = {"error": str(exc)}
                tool_records.append({"tool_name": tool_name, "duration_ms": duration, "status": "error"})
                _event(state, "error", message=f"Tool {tool_name} failed: {exc}", recoverable=True)
                _event(state, "tool_done", tool=tool_name, result_preview=f"Error: {exc}", duration_ms=duration)
                
                if logger:
                    logger.log_tool_failed(tool_name, duration_ms=duration, error_message=str(exc))

        state["tool_results"] = results
        _record_stage_timing(state, "execute_tools", t_stage, ts_start)
        
        if logger:
            logger.log_node_completed(
                "execute_tools",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"tools_executed": len(results)},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("execute_tools", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


def fuse_modalities_node(state: AgentState) -> AgentState:
    """
    Perform genuine cross-modal information fusion when 2+ valid sources are present.
    Combines findings with source attribution, correlations, and contradictions.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("fuse_modalities")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        extracted = state.get("extracted_texts", {})
        file_types = state.get("file_types", {})
        statuses = state.get("modality_statuses", {})
        audio_meta = state.get("_audio_metadata", {})   # type: ignore[attr-defined]
        rag_context = state.get("rag_context", "")

        valid_sources: list[dict] = []
        failed_sources: list[dict] = []

        for fn, txt in extracted.items():
            st = statuses.get(fn, {})
            ftype = "url" if fn.startswith("youtube:") else file_types.get(fn, "text")
            if st.get("status") == "error":
                failed_sources.append({
                    "file": fn,
                    "file_type": ftype,
                    "error": st.get("error", "Extraction failed"),
                })
                continue
            if txt and txt.strip():
                valid_sources.append({
                    "file": fn,
                    "modality": ftype,
                    "text": txt,
                    "metadata": audio_meta.get(fn, {}) if ftype == "audio" else {},
                })

        if len(valid_sources) < 2:
            state["fusion_context"] = {
                "performed": False,
                "failed_sources": failed_sources,
            }
            _record_stage_timing(state, "fuse_modalities", t_stage, ts_start, status="skipped")
            
            if logger:
                logger.log_node_completed(
                    "fuse_modalities",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    metadata={"status": "skipped"},
                )
            
            return state

        modalities = sorted({s["modality"] for s in valid_sources})
        _event(
            state,
            "fusion_status",
            status="running",
            modalities=modalities,
            source_count=len(valid_sources),
        )
        t0 = time.time()
        try:
            fusion = fuse_modalities(
                sources=valid_sources,
                user_query=state.get("user_query", ""),
                rag_context=rag_context,
                failed_sources=failed_sources,
            )
            duration_ms = round((time.time() - t0) * 1000)
            fusion["duration_ms"] = duration_ms
            state["fusion_context"] = fusion
            _event(
                state,
                "fusion_status",
                status="done",
                modalities=fusion.get("modalities", modalities),
                source_count=len(valid_sources),
                correlations_count=len(fusion.get("correlations", [])),
                contradictions_count=len(fusion.get("contradictions", [])),
                duration_ms=duration_ms,
            )
            _record_stage_timing(state, "fuse_modalities", t_stage, ts_start, status="done")
        except Exception as exc:
            duration_ms = round((time.time() - t0) * 1000)
            if is_rate_limit_error(exc):
                _inc_rate_limit_error(state)
            state["fusion_context"] = {
                "performed": False,
                "error": str(exc),
                "failed_sources": failed_sources,
            }
            _event(
                state,
                "fusion_status",
                status="error",
                modalities=modalities,
                error=str(exc),
                duration_ms=duration_ms,
            )
            _record_stage_timing(
                state,
                "fuse_modalities",
                t_stage,
                ts_start,
                status="error",
                error_category="rate_limit" if is_rate_limit_error(exc) else "fusion_error",
            )
        
        if logger:
            logger.log_node_completed(
                "fuse_modalities",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"valid_sources": len(valid_sources), "status": state["fusion_context"].get("performed", False)},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("fuse_modalities", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise


def _format_rate_limit_fallback(
    fusion_ctx: Dict[str, Any],
    failed_files: list[dict],
    tool_results: Dict[str, Any],
    err_msg: str,
) -> str:
    """Build a truthful, structured response when final LLM synthesis hits HTTP 429."""
    lines = [
        "> **Notice (HTTP 429 Rate Limit):** Final LLM synthesis exceeded the provider's output-tokens-per-minute limit. "
        "Below are the verified findings extracted before the rate limit occurred.",
        "",
    ]
    if fusion_ctx.get("performed"):
        if fusion_ctx.get("attributed_findings"):
            lines.append("### Verified Findings by Source")
            for item in fusion_ctx["attributed_findings"]:
                src = item.get("source", "unknown")
                mod = item.get("modality", "text")
                lines.append(f"- **[{src} ({mod})]**")
                for kp in item.get("key_points", []):
                    lines.append(f"  - {kp}")
            lines.append("")
        if fusion_ctx.get("correlations"):
            lines.append("### Cross-Modal Correlations (Inferred)")
            for c in fusion_ctx["correlations"]:
                lines.append(f"- {c}")
            lines.append("")
        if fusion_ctx.get("contradictions"):
            lines.append("### Contradictions / Discrepancies")
            for c in fusion_ctx["contradictions"]:
                lines.append(f"- {c}")
            lines.append("")
        if fusion_ctx.get("synthesis_brief"):
            lines.append("### Summary Brief")
            lines.append(fusion_ctx["synthesis_brief"])
            lines.append("")
    elif tool_results:
        lines.append("### Completed Tool Results")
        for tname, res in tool_results.items():
            if tname == "extract_text":
                continue
            lines.append(f"- **{tname}**: {str(res)[:400]}")
        lines.append("")

    if failed_files:
        lines.append("### Failed Modalities")
        for f in failed_files:
            lines.append(f"- **{f['file']}** ({f.get('file_type', '?')}): {f.get('error', 'Processing failed')}")
        lines.append("")

    lines.append(f"*(Provider detail: {err_msg[:180]})*")
    return "\n".join(lines).strip()


def synthesize_node(state: AgentState) -> AgentState:
    """Combine all tool results and cross-modal fusion context into a final text response."""
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("synthesize")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()
        tool_results = state.get("tool_results", {})
        rag_context  = state.get("rag_context", "")
        extracted    = state.get("extracted_texts", {})
        audio_meta   = state.get("_audio_metadata", {})   # type: ignore[attr-defined]
        file_types   = state.get("file_types", {})
        statuses     = state.get("modality_statuses", {})
        fusion_ctx   = state.get("fusion_context", {})

        # ── Check if audio was the ONLY input modality ────────────────────────────
        audio_files = [fn for fn, ft in file_types.items() if ft == "audio"]
        non_audio_extracted = {
            fn: txt for fn, txt in extracted.items()
            if file_types.get(fn) != "audio" and statuses.get(fn, {}).get("status") != "error"
        }
        failed_files = [
            {"file": fn, **st} for fn, st in statuses.items() if st.get("status") == "error"
        ]
        has_audio = bool(audio_files)
        is_audio_only = has_audio and len(non_audio_extracted) == 0 and len(failed_files) == 0
        fusion_performed = bool(fusion_ctx.get("performed"))

        context_parts = []

        # ── Audio metadata / transcript section ───────────────────────────────────
        if has_audio and audio_meta:
            for fn in audio_files:
                meta = audio_meta.get(fn, {})
                transcript_text = extracted.get(fn, "")
                is_real_transcript = meta.get("vad") == "speech" and meta.get("word_count", 0) > 0

                audio_section = f"### Audio Metadata: {fn}\n"
                audio_section += f"- Duration: {meta.get('duration_s', '?')}s | Language: {meta.get('language', 'unknown').upper()} | Confidence: {int(meta.get('confidence', 0) * 100)}% | VAD: {meta.get('vad', 'unknown')} | Words: {meta.get('word_count', 0)}\n"

                # Avoid duplicating full transcript when fusion_context already holds attributed findings
                if not fusion_performed:
                    if is_real_transcript:
                        audio_section += f"\nFull transcript:\n{transcript_text}\n"
                        segs = meta.get("segments", [])[:5]
                        if segs:
                            audio_section += "\nFirst segments (with timestamps):\n"
                            for s in segs:
                                audio_section += f"  [{s['start']:.1f}s → {s['end']:.1f}s] {s['text']} (conf: {s['confidence']})\n"
                    else:
                        audio_section += f"\nTranscript: {transcript_text}\n"

                context_parts.append(audio_section)

        # ── Non-audio extracted content & RAG (only when fusion did NOT already distill them) ─
        if not fusion_performed:
            if non_audio_extracted:
                context_parts.append(
                    "### Extracted Content (Source-Attributed)\n" +
                    "\n".join(
                        f"[{fn} ({file_types.get(fn, 'text')})]: {txt[:1800]}"
                        for fn, txt in non_audio_extracted.items()
                    )
                )
            if rag_context:
                context_parts.append(f"### Relevant Document Sections\n{rag_context[:1500]}")

        # ── Structured Cross-Modal Fusion (compact, non-redundant) ────────────────
        if fusion_performed:
            fusion_block = ["### Cross-Modal Information Fusion"]
            if fusion_ctx.get("attributed_findings"):
                fusion_block.append("Attributed Findings:\n" + json.dumps(fusion_ctx["attributed_findings"], indent=1))
            if fusion_ctx.get("correlations"):
                fusion_block.append("Correlations:\n- " + "\n- ".join(fusion_ctx["correlations"]))
            if fusion_ctx.get("contradictions"):
                fusion_block.append("Contradictions:\n- " + "\n- ".join(fusion_ctx["contradictions"]))
            if fusion_ctx.get("synthesis_brief"):
                fusion_block.append(f"Fusion Brief: {fusion_ctx['synthesis_brief']}")
            context_parts.append("\n".join(fusion_block))

        if failed_files:
            failed_lines = [
                f"- {f['file']} ({f.get('file_type', '?')}): {f.get('error', 'Processing failed')}"
                for f in failed_files
            ]
            context_parts.append("### Failed Modalities (Partial Failure)\n" + "\n".join(failed_lines))

        if tool_results:
            # Omit redundant extract_text summary and answer_question prose when fusion already ran
            filtered_tools = {
                k: v for k, v in tool_results.items()
                if k != "extract_text" and not (fusion_performed and k == "answer_question")
            }
            if filtered_tools:
                context_parts.append("### Tool Results\n" + json.dumps(filtered_tools, indent=1)[:1500])

        # ── Build synthesis prompt ────────────────────────────────────────────────
        if is_audio_only and audio_meta:
            first_meta = next(iter(audio_meta.values()), {})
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
            elif fusion_performed:
                task_instruction = (
                    "Write a concise, well-structured unified response (under ~500 words) integrating all valid modalities above:\n"
                    "1. **Findings by Source**: summarize key verified facts from each file with explicit `[filename]` attribution.\n"
                    "2. **Cross-Modal Correlations & Contradictions**: explain how the modalities connect and note any discrepancies.\n"
                    "3. **Recommended Actions / Inspection Steps**: clearly distinguish **verified facts** from **diagnostic inferences**.\n"
                    "If any modality failed (under Failed Modalities), explicitly report it without fabricating content."
                )
            else:
                task_instruction = (
                    "Based on all the above, provide a clear, well-formatted text response to the user's query. "
                    "Use markdown formatting where helpful (bullets, bold, headers). "
                    "If summarizing: include 1-line summary, 3 bullet points, 5-sentence paragraph. "
                    "If any uploaded file failed to process, clearly note the failure."
                )

        synthesis_prompt = f"""User query: {state.get('user_query', '')}

{chr(10).join(context_parts)}

TASK: {task_instruction}
"""
        try:
            response = invoke_llm(
                [HumanMessage(content=synthesis_prompt)],
                max_tokens=settings.llm_max_output_tokens,
                stage="synthesize",
            )
            state["final_response"] = response.content
            _event(state, "final", content=response.content)
            _record_stage_timing(state, "synthesize", t_stage, ts_start, status="done")
        except Exception as exc:
            if is_rate_limit_error(exc):
                _inc_rate_limit_error(state)
                _event(
                    state,
                    "error",
                    message="Provider rate limit (HTTP 429) exceeded during final synthesis. Returning verified findings from completed stages.",
                    recoverable=True,
                )
                fallback = _format_rate_limit_fallback(fusion_ctx, failed_files, tool_results, str(exc))
                state["final_response"] = fallback
                _event(state, "final", content=fallback)
                _record_stage_timing(
                    state, "synthesize", t_stage, ts_start, status="error", error_category="rate_limit"
                )
            else:
                _record_stage_timing(
                    state, "synthesize", t_stage, ts_start, status="error", error_category="llm_error"
                )
                raise

        tracker = get_request_usage_tracker()
        if tracker is not None and tracker.exact:
            state["tokens_input"] = tracker.tokens_input
            state["tokens_output"] = tracker.tokens_output
            _event(state, "usage", **tracker.to_dict())

        _event(state, "done")
        
        if logger:
            logger.log_node_completed(
                "synthesize",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"response_length": len(state.get("final_response", "")), "tools_used": len(tool_results)},
            )
        
        return state
    
    except Exception as e:
        if logger:
            logger.log_node_failed("synthesize", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise
