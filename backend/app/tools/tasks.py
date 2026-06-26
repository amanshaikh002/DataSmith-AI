"""
LLM-backed task tools: summarize, sentiment, explain_code, answer_question, compare_content.
All use Gemini 1.5 Flash.
"""
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings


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

def _call(system: str, user: str) -> str:
    response = _get_llm().invoke([SystemMessage(content=system), HumanMessage(content=user)])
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
    raw = _call(system, text[:6000])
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
    raw = _call(system, text[:4000])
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
    raw = _call(system, code[:5000])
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
    answer = _call(system, prompt)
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
