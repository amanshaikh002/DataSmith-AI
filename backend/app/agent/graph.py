from langgraph.graph import StateGraph, END

from .state import AgentState
from .nodes import (
    extract_inputs_node,
    build_rag_index_node,
    detect_intent_node,
    ask_followup_node,
    plan_tools_node,
    rag_retrieve_node,
    execute_tools_node,
    fuse_modalities_node,
    synthesize_node,
)
from .edges import route_after_clarification_check


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("extract_inputs", extract_inputs_node)
    graph.add_node("build_rag_index", build_rag_index_node)
    graph.add_node("detect_intent", detect_intent_node)
    graph.add_node("ask_followup", ask_followup_node)
    graph.add_node("plan_tools", plan_tools_node)
    graph.add_node("rag_retrieve", rag_retrieve_node)
    graph.add_node("execute_tools", execute_tools_node)
    graph.add_node("fuse_modalities", fuse_modalities_node)
    graph.add_node("synthesize", synthesize_node)

    graph.set_entry_point("extract_inputs")
    graph.add_edge("extract_inputs", "build_rag_index")
    graph.add_edge("build_rag_index", "detect_intent")

    graph.add_conditional_edges(
        "detect_intent",
        route_after_clarification_check,
        {"ask_followup": "ask_followup", "plan_tools": "plan_tools"},
    )

    graph.add_edge("ask_followup", END)
    graph.add_edge("plan_tools", "rag_retrieve")
    graph.add_edge("rag_retrieve", "execute_tools")
    graph.add_edge("execute_tools", "fuse_modalities")
    graph.add_edge("fuse_modalities", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


agent_graph = build_graph()
