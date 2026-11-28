"""
LLM-backed task tools: summarize, sentiment, explain_code, answer_question, compare_content.
All use Gemini 1.5 Flash.
"""
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..llm_client import build_llm as _build_llm, invoke_llm, is_rate_limit_error


def _call(system: str, user: str, max_tokens: int | None = None, stage: str = "task") -> str:
    response = invoke_llm(
        [SystemMessage(content=system), HumanMessage(content=user)],
        max_tokens=max_tokens or settings.llm_task_max_tokens,
        stage=stage,
    )
    return response.content.strip()


def summarize(text: str) -> dict:
    system = """You are a summarization assistant. Given text, return a JSON object:
{
  "one_line": "...",
  "bullets": ["point1", "point2", "point3"],
  "five_sentences": "..."
}
Return ONLY valid JSON."""
    import json, re
    raw = _call(system, text[:6000], stage="summarize")
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        return json.loads(match.group(0)) if match else {"one_line": raw, "bullets": [], "five_sentences": raw}


def analyze_sentiment(text: str) -> dict:
    system = """Analyze sentiment. Return JSON:
{
  "label": "Positive"|"Negative"|"Neutral"|"Mixed",
  "confidence": 0.0-1.0,
  "justification": "one sentence"
}
Return ONLY valid JSON."""
    import json, re
    raw = _call(system, text[:4000], stage="analyze_sentiment")
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        return json.loads(match.group(0)) if match else {"label": "Unknown", "confidence": 0, "justification": raw}


def explain_code(code: str) -> dict:
    system = """You are a code analysis expert. Given code, return JSON:
{
  "language": "...",
  "explanation": "what the code does",
  "bugs": ["bug1", "bug2"] or [],
  "time_complexity": "O(...)",
  "space_complexity": "O(...)"
}
Return ONLY valid JSON."""
    import json, re
    raw = _call(system, code[:5000], stage="explain_code")
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        return json.loads(match.group(0)) if match else {"language": "unknown", "explanation": raw, "bugs": [], "time_complexity": "unknown", "space_complexity": "unknown"}


def answer_question(question: str, context: str) -> dict:
    system = (
        "You are a helpful, knowledgeable assistant. "
        "If the context contains OCR-extracted text from an image, use it to answer questions about that image. "
        "If context is empty or minimal, use your own knowledge. "
        "Answer clearly, directly, and in a friendly tone."
    )
    if context and context.strip():
        prompt = f"Context (extracted from uploaded file):\n{context}\n\nUser question: {question}\n\nAnswer:"
    else:
        prompt = question
    answer = _call(system, prompt, stage="answer_question")
    return {"answer": answer}


def compare_content(text_a: str, text_b: str, label_a: str = "Source A", label_b: str = "Source B") -> dict:
    system = """Compare two pieces of content and return JSON:
{
  "same_topic": true/false,
  "common_themes": ["theme1", "theme2"],
  "differences": ["diff1", "diff2"],
  "analysis": "2-3 sentence comparative analysis"
}
Return ONLY valid JSON."""
    import json, re
    user = f"[{label_a}]:\n{text_a[:3000]}\n\n[{label_b}]:\n{text_b[:3000]}"
    raw = _call(system, user)
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        return json.loads(match.group(0)) if match else {"same_topic": False, "common_themes": [], "differences": [], "analysis": raw}


def compare_multiple(sources: list[dict]) -> dict:
    """Compare 2 or more attributed sources ({label, modality, text}) and return structured comparison."""
    import json, re
    if len(sources) == 2:
        return compare_content(
            sources[0].get("text", ""),
            sources[1].get("text", ""),
            f"{sources[0].get('label', 'Source A')} ({sources[0].get('modality', 'text')})",
            f"{sources[1].get('label', 'Source B')} ({sources[1].get('modality', 'text')})",
        )

    system = """Compare all provided sources across modalities and return JSON:
{
  "same_topic": true/false,
  "common_themes": ["theme1", "theme2"],
  "differences": ["diff1", "diff2"],
  "contradictions": ["contradiction1"],
  "analysis": "3-4 sentence comparative analysis referencing specific sources"
}
Return ONLY valid JSON."""
    per_source_limit = max(1000, 6000 // max(len(sources), 1))
    formatted = "\n\n".join(
        f"[{s.get('label', 'Source')} | {s.get('modality', 'text')}]:\n{s.get('text', '')[:per_source_limit]}"
        for s in sources
    )
    raw = _call(system, formatted)
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        return json.loads(match.group(0)) if match else {
            "same_topic": False,
            "common_themes": [],
            "differences": [],
            "contradictions": [],
            "analysis": raw,
        }


def fuse_modalities(
    sources: list[dict],
    user_query: str,
    rag_context: str = "",
    failed_sources: list[dict] | None = None,
) -> dict:
    """
    Perform cross-modal information fusion across multiple extracted sources.
    Identifies source-attributed findings, cross-modal correlations, and contradictions.
    """
    import json, re

    system = """You are a Cross-Modal Information Fusion engine.
Given extracted content from multiple inputs/modalities (PDF, Image OCR, Audio Transcript, Text, URL) and a user query:
1. Extract the most relevant facts from each source, preserving exact source attribution.
2. Identify CORRELATIONS — where findings from different modalities support, explain, or connect to each other.
3. Identify CONTRADICTIONS or discrepancies between modalities (if any; otherwise return []).
4. Produce a concise synthesis_brief that integrates all modalities to answer the user's request.

Return ONLY valid JSON with this exact schema:
{
  "attributed_findings": [
    {"source": "<filename>", "modality": "<pdf|image|audio|text|url>", "key_points": ["point 1", "point 2"]}
  ],
  "correlations": ["correlation connecting source A and source B"],
  "contradictions": ["discrepancy between sources, if any"],
  "synthesis_brief": "Unified cross-modal summary combining all valid sources"
}"""

    per_source_limit = max(800, 4500 // max(len(sources), 1))
    source_blocks = []
    for s in sources:
        meta_note = ""
        if s.get("modality") == "audio" and s.get("metadata"):
            m = s["metadata"]
            meta_note = f" (duration={m.get('duration_s', '?')}s, lang={m.get('language', '?')}, conf={int(m.get('confidence', 0)*100)}%)"
        source_blocks.append(
            f"### Source: {s.get('file')} [modality: {s.get('modality')}]{meta_note}\n"
            f"{s.get('text', '')[:per_source_limit]}"
        )

    user_parts = [f"User query: {user_query or '(general analysis)'}", "\n".join(source_blocks)]
    if rag_context:
        user_parts.append(f"### Top Retrieved RAG Chunks\n{rag_context[:1500]}")
    if failed_sources:
        failed_desc = ", ".join(f"{f['file']} ({f.get('file_type', '?')}): {f.get('error', 'failed')}" for f in failed_sources)
        user_parts.append(f"### Failed Modalities (do not fabricate data for these)\n{failed_desc}")

    raw = _call(system, "\n\n".join(user_parts), stage="fuse_modalities")
    try:
        parsed = json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except Exception:
                parsed = None
        else:
            parsed = None

    if not isinstance(parsed, dict):
        parsed = {
            "attributed_findings": [
                {"source": s.get("file", "unknown"), "modality": s.get("modality", "text"), "key_points": [s.get("text", "")[:240]]}
                for s in sources
            ],
            "correlations": [],
            "contradictions": [],
            "synthesis_brief": raw,
        }

    return {
        "performed": True,
        "modalities": sorted({s.get("modality", "text") for s in sources}),
        "sources": [s.get("file") for s in sources],
        "attributed_findings": parsed.get("attributed_findings", []),
        "correlations": parsed.get("correlations", []),
        "contradictions": parsed.get("contradictions", []),
        "synthesis_brief": parsed.get("synthesis_brief", ""),
        "failed_sources": failed_sources or [],
    }
