from .state import AgentState


def route_after_clarification_check(state: AgentState) -> str:
    if state.get("needs_clarification"):
        return "ask_followup"
    return "plan_tools"


def route_after_rag(state: AgentState) -> str:
    """Always proceed to tool execution after RAG retrieve."""
    return "execute_tools"
