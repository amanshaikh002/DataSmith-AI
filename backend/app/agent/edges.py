from .state import AgentState


def route_after_clarification_check(state: AgentState) -> str:
    # Only ask for clarification when LLM says so AND there is genuinely no query AND no files
    has_query = bool(state.get("user_query", "").strip())
    has_files = bool(state.get("raw_files"))
    if state.get("needs_clarification") and not has_query and not has_files:
        return "ask_followup"
    return "plan_tools"


def route_after_rag(state: AgentState) -> str:
    """Always proceed to tool execution after RAG retrieve."""
    return "execute_tools"
