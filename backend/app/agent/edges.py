from .state import AgentState

# Confidence thresholds below which we ask for clarification
_THRESHOLD: dict[str, float] = {
    "MULTI_INTENT":  0.55,   # "analyze this" — ask if LLM is unsure between 2+ tasks
    "SCOPE_UNCLEAR": 0.60,   # "compare" with no aspect specified
}


def route_after_clarification_check(state: AgentState) -> str:
    """
    Multi-layer ambiguity-aware routing.

    Layer 1 — heuristic hard rules (override LLM):
      • Any query text + any files → always proceed (LLM already set CLEAR from heuristics)

    Layer 2 — taxonomy + confidence gating:
      • EMPTY        → always ask
      • FILE_NO_TASK → always ask (file present but zero instruction)
      • MULTI_INTENT → ask only when confidence < 0.55
      • SCOPE_UNCLEAR→ ask only when confidence < 0.60
      • CLEAR        → always proceed

    Layer 3 — final safety net:
      • If we still somehow ended up here with both query and files, proceed.
    """
    query      = state.get("user_query", "").strip()
    has_files  = bool(state.get("raw_files"))
    ambiguity  = state.get("ambiguity_type", "CLEAR")
    confidence = float(state.get("intent_confidence", 0.8))
    needs_clar = state.get("needs_clarification", False)

    # Layer 1: if the LLM already flipped needs_clarification=False via heuristics → proceed
    if not needs_clar:
        return "plan_tools"

    # Layer 2: taxonomy-aware decision
    if ambiguity == "EMPTY":
        return "ask_followup"

    if ambiguity == "FILE_NO_TASK":
        # Only if no query at all — a single word query means "do that"
        if not query:
            return "ask_followup"
        return "plan_tools"

    if ambiguity == "MULTI_INTENT":
        if confidence < _THRESHOLD["MULTI_INTENT"]:
            return "ask_followup"
        return "plan_tools"

    if ambiguity == "SCOPE_UNCLEAR":
        if confidence < _THRESHOLD["SCOPE_UNCLEAR"]:
            return "ask_followup"
        return "plan_tools"

    # Layer 3: safety net — never block a user who gave us something
    if query or has_files:
        return "plan_tools"

    return "ask_followup"


def route_after_rag(state: AgentState) -> str:
    """Always proceed to tool execution after RAG retrieve."""
    return "execute_tools"


def route_after_intent(state: AgentState) -> str:
    """
    Route after intent/plan validation.
    If task decomposition should be used, go to task execution.
    Otherwise, use direct execution path (RAG → execute_tools).
    """
    should_decompose = state.get("should_use_task_decomposition", False)
    
    if should_decompose:
        return "task_execution"
    else:
        return "direct_execution"
