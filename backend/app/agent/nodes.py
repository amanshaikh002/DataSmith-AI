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

_llm = ChatGroq(
    model=settings.groq_model,
    groq_api_key=settings.groq_api_key,
    temperature=0.2,
)

YOUTUBE_RE = re.compile(
    r"(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)([A-Za-z0-9_\-]{11})"
)

INTENT_SYSTEM = """You are an intent classifier for a multi-modal AI agent.
Given the user query and extracted file contents, return a JSON object:
{
  "intent": one of ["summarize","sentiment","explain_code","answer_question","compare_content","transcribe","extract_only"],
  "needs_clarification": true/false,
  "clarification_question": "..." (only when needs_clarification is true),
  "plan": ["tool1","tool2",...],
  "detected_urls": ["url1","url2",...]
}

Available tools: extract_text, fetch_youtube_transcript, fetch_url, summarize,
analyze_sentiment, explain_code, answer_question, compare_content.

STRICT RULES — read carefully:
1. Always include "extract_text" first if ANY files were uploaded.
2. Set needs_clarification=true ONLY when the query is completely empty AND no files are uploaded.
   - "What is this image?" → needs_clarification=false, intent=answer_question
   - "Explain" → needs_clarification=false, intent=explain_code (if code detected) or answer_question
   - "Summarize" → needs_clarification=false, intent=summarize
   - "What does this say?" → needs_clarification=false, intent=answer_question
   - ANY question word (what/how/why/who/where/when) → needs_clarification=false
   - File uploaded + ANY query → needs_clarification=false
   - File uploaded + NO query → needs_clarification=true (ask what to do with it)
3. If a YouTube URL is found anywhere, add fetch_youtube_transcript to plan.
4. For compare_content: only when multiple files uploaded AND user asks for comparison.
5. Return ONLY valid JSON — no markdown, no code fences.

Common plan patterns:
- Image + "what/describe/explain" → ["extract_text", "answer_question"]
- PDF + "summarize" → ["extract_text", "summarize"]
- PDF + question → ["extract_text", "answer_question"]
- Audio alone + no query → ["extract_text", "summarize"]
- Code image + "explain" → ["extract_text", "explain_code"]
- PDF with YT URL + "summarize YT" → ["extract_text", "fetch_youtube_transcript", "summarize"]
"""


def _event(state: AgentState, type_: str, **data) -> None:
    state["events"].append({"type": type_, **data})


def extract_inputs_node(state: AgentState) -> AgentState:
    """OCR images, parse PDFs, transcribe audio for all uploaded files."""
    extracted: Dict[str, str] = {}
    for filename, file_bytes in state.get("raw_files", {}).items():
        ftype = state["file_types"].get(filename, "text")
        t0 = time.time()
        try:
            if ftype == "image":
                text = ocr_image(file_bytes)
            elif ftype == "pdf":
                text = extract_pdf(file_bytes)
            elif ftype == "audio":
                text = transcribe_audio(file_bytes, filename)
            else:
                text = file_bytes.decode("utf-8", errors="replace")
            duration = round((time.time() - t0) * 1000)
            extracted[filename] = text
            _event(state, "extracted", file=filename, text=text[:500], duration_ms=duration)
        except Exception as exc:
            extracted[filename] = f"[Extraction failed: {exc}]"
            _event(state, "error", message=f"Could not extract {filename}: {exc}", recoverable=True)

    state["extracted_texts"] = extracted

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


def detect_intent_node(state: AgentState) -> AgentState:
    """Use Gemini to classify intent and produce the tool plan."""
    extracted_summary = "\n".join(
        f"[{fn}]: {txt[:300]}..." for fn, txt in state.get("extracted_texts", {}).items()
    )
    user_msg = f"User query: {state.get('user_query', '')}\n\nExtracted content:\n{extracted_summary}"
    if state.get("detected_urls"):
        user_msg += f"\n\nDetected URLs: {', '.join(state['detected_urls'])}"

    response = _llm.invoke([SystemMessage(content=INTENT_SYSTEM), HumanMessage(content=user_msg)])
    try:
        parsed = json.loads(response.content)
    except json.JSONDecodeError:
        # Fallback: extract JSON from response
        match = re.search(r"\{.*\}", response.content, re.DOTALL)
        parsed = json.loads(match.group(0)) if match else {}

    state["intent"] = parsed.get("intent", "answer_question")
    state["needs_clarification"] = parsed.get("needs_clarification", False)
    state["clarification_question"] = parsed.get("clarification_question", "")
    state["plan"] = parsed.get("plan", ["answer_question"])

    # Merge detected URLs from LLM with regex-found ones
    llm_urls = parsed.get("detected_urls", [])
    state["detected_urls"] = list(set(state.get("detected_urls", []) + llm_urls))

    _event(state, "plan", steps=state["plan"])
    return state


def ask_followup_node(state: AgentState) -> AgentState:
    """Emit a follow-up question and halt the graph."""
    _event(state, "followup", question=state.get("clarification_question", "Could you clarify what you'd like me to do?"))
    state["final_response"] = ""
    return state


def plan_tools_node(state: AgentState) -> AgentState:
    """Estimate cost and emit the cost event."""
    # Rough token estimate: 4 chars ≈ 1 token
    all_text = state.get("user_query", "") + " ".join(state.get("extracted_texts", {}).values())
    estimated_input_tokens = len(all_text) // 4
    estimated_output_tokens = 400
    state["tokens_input"] = estimated_input_tokens
    state["tokens_output"] = estimated_output_tokens
    _event(
        state,
        "cost",
        tokens=estimated_input_tokens + estimated_output_tokens,
        estimate=f"Free tier ({settings.groq_model})",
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
    """Combine all tool results into a final text response using Gemini."""
    tool_results = state.get("tool_results", {})
    rag_context = state.get("rag_context", "")
    extracted = state.get("extracted_texts", {})

    context_parts = []
    if extracted:
        context_parts.append("### Extracted Content\n" + "\n".join(f"[{fn}]: {txt[:1000]}" for fn, txt in extracted.items()))
    if rag_context:
        context_parts.append(f"### Relevant Document Sections\n{rag_context}")
    if tool_results:
        context_parts.append("### Tool Results\n" + json.dumps(tool_results, indent=2))

    synthesis_prompt = f"""User query: {state.get('user_query', '')}

{chr(10).join(context_parts)}

Based on all the above, provide a clear, well-formatted text response to the user's query.
Output text only. No JSON. Use markdown formatting where helpful (bullets, bold, headers).
If the result includes a summary, use: 1-line summary, then 3 bullet points, then 5-sentence paragraph.
"""
    response = _llm.invoke([HumanMessage(content=synthesis_prompt)])
    state["final_response"] = response.content
    _event(state, "final", content=response.content)
    _event(state, "done")
    return state
