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
from .task_nodes import (
    plan_tasks_node,
    validate_plan_node,
    execute_task_graph_node,
    aggregate_task_results_node,
)
from .edges import route_after_clarification_check, route_after_intent


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Existing nodes
    graph.add_node("extract_inputs", extract_inputs_node)
    graph.add_node("build_rag_index", build_rag_index_node)
    graph.add_node("detect_intent", detect_intent_node)
    graph.add_node("ask_followup", ask_followup_node)
    graph.add_node("plan_tools", plan_tools_node)
    graph.add_node("rag_retrieve", rag_retrieve_node)
    graph.add_node("execute_tools", execute_tools_node)
    graph.add_node("fuse_modalities", fuse_modalities_node)
    graph.add_node("synthesize", synthesize_node)
    
    # Phase 2 task decomposition nodes
    graph.add_node("plan_tasks", plan_tasks_node)
    graph.add_node("validate_plan", validate_plan_node)
    graph.add_node("execute_task_graph", execute_task_graph_node)
    graph.add_node("aggregate_task_results", aggregate_task_results_node)

    # Graph flow
    graph.set_entry_point("extract_inputs")
    graph.add_edge("extract_inputs", "build_rag_index")
    graph.add_edge("build_rag_index", "detect_intent")

    # After intent detection, check for clarification needed
    graph.add_conditional_edges(
        "detect_intent",
        route_after_clarification_check,
        {"ask_followup": "ask_followup", "plan_tools": "plan_tools"},
    )

    graph.add_edge("ask_followup", END)
    
    # After plan_tools, route to task planning (Phase 2)
    graph.add_edge("plan_tools", "plan_tasks")
    graph.add_edge("plan_tasks", "validate_plan")
    
    # After validation, conditionally route
    graph.add_conditional_edges(
        "validate_plan",
        route_after_intent,
        {
            "task_execution": "execute_task_graph",
            "direct_execution": "rag_retrieve",
        },
    )
    
    # Task execution path (Phase 2)
    graph.add_edge("execute_task_graph", "aggregate_task_results")
    graph.add_edge("aggregate_task_results", "fuse_modalities")
    
    # Direct execution path (existing)
    graph.add_edge("rag_retrieve", "execute_tools")
    graph.add_edge("execute_tools", "fuse_modalities")
    
    # Both paths converge at fuse_modalities
    graph.add_edge("fuse_modalities", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


agent_graph = build_graph()
