"""
Phase 2 LangGraph nodes for task decomposition and execution.
Integrates with existing graph between detect_intent and execute_tools.

All nodes are ASYNC to work properly with FastAPI and LangGraph's async streaming.
"""
import asyncio
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from ..tasks.planner import plan_tasks_async
from ..tasks.executor import execute_task_plan
from ..tasks.schemas import PlanRequest, TaskPlan, ExecutionStatus
from ..tools.registry import run_tool
from .state import AgentState


def _event(state: AgentState, type_: str, **data) -> None:
    """Helper to emit SSE events."""
    state["events"].append({"type": type_, **data})


def _record_stage_timing(
    state: AgentState,
    stage_name: str,
    t0: float,
    start_ts: str,
    status: str = "done",
    error_category: Optional[str] = None,
) -> None:
    """Record timing for a pipeline stage."""
    timings = state.setdefault("stage_timings", {})
    timings[stage_name] = {
        "start_timestamp": start_ts,
        "end_timestamp": datetime.now(timezone.utc).isoformat(),
        "duration_ms": round((time.time() - t0) * 1000, 2),
        "status": status,
        "error_category": error_category,
    }


async def plan_tasks_node(state: AgentState) -> AgentState:
    """
    Determine if request requires task decomposition.
    For simple requests, bypass and use direct execution.
    For complex requests, generate a TaskPlan.
    
    ASYNC node - properly awaits planner in FastAPI context.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("plan_tasks")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()

        # Check if we should decompose using FAST heuristic (no LLM call)
        request = PlanRequest(
            user_query=state.get("user_query", ""),
            has_files=bool(state.get("raw_files")),
            file_types=list(state.get("file_types", {}).values()) if state.get("file_types") else None,
            detected_intent=state.get("intent", ""),
        )

        # Quick heuristic check - if False, skip planner entirely
        from ..tasks.planner import should_decompose as check_should_decompose
        if not check_should_decompose(request):
            # Simple request - no task decomposition needed
            state["should_use_task_decomposition"] = False
            state["task_plan"] = None
            _record_stage_timing(state, "plan_tasks", t_stage, ts_start, status="skipped")
            return state

        # Complex request detected by heuristic - now run LLM planner
        # Use await with existing event loop (FastAPI manages it)
        try:
            plan_response = await plan_tasks_async(request)  # ✅ AWAIT not asyncio.run()
        except Exception as e:
            # Other planning errors - still recoverable, just use direct execution
            import logging
            logging.error(f"Task planning error (non-fatal): {e}")
            state["should_use_task_decomposition"] = False
            state["task_plan"] = None
            _record_stage_timing(state, "plan_tasks", t_stage, ts_start, status="skipped")
            return state

        # Store planning result
        state["should_use_task_decomposition"] = plan_response.should_decompose
        state["task_plan"] = plan_response.plan.dict_serializable() if plan_response.plan else None

        if plan_response.should_decompose and plan_response.plan:
            _event(
                state,
                "plan_created",
                plan_id=plan_response.plan.plan_id,
                total_tasks=plan_response.plan.total_tasks,
                tasks=[t.dict_serializable() for t in plan_response.plan.tasks],
                reasoning=plan_response.reasoning,
            )

        _record_stage_timing(state, "plan_tasks", t_stage, ts_start, status="done")
        
        if logger:
            logger.log_node_completed(
                "plan_tasks",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"decompose": state.get("should_use_task_decomposition", False)},
            )

        return state
    except Exception as e:
        if logger:
            logger.log_node_failed("plan_tasks", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise

async def validate_plan_node(state: AgentState) -> AgentState:
    """
    Validate the generated task plan before execution.
    If plan is invalid, fall back to direct execution.
    
    This node is skipped if no decomposition is planned.
    
    ASYNC node - proper async context for FastAPI.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("validate_plan")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()

        if not state.get("should_use_task_decomposition"):
            # No plan to validate - simple request path
            _record_stage_timing(state, "validate_plan", t_stage, ts_start, status="skipped")
            return state

        plan_dict = state.get("task_plan")
        if not plan_dict:
            state["should_use_task_decomposition"] = False
            _record_stage_timing(state, "validate_plan", t_stage, ts_start, status="skipped")
            return state

        try:
            # Reconstruct TaskPlan from dict
            task_plan = TaskPlan(**plan_dict)

            # Basic validation already done in planner, but re-validate for safety
            # Check task count
            if task_plan.total_tasks > 6:
                raise ValueError(f"Plan has {task_plan.total_tasks} tasks (max 6)")

            # Reserialize for state storage
            state["task_plan"] = task_plan.dict_serializable()

            _event(
                state,
                "plan_validated",
                plan_id=task_plan.plan_id,
                total_tasks=task_plan.total_tasks,
            )

        except Exception as e:
            # Invalid plan - fall back to direct execution
            import logging
            logging.error(f"Plan validation failed (non-fatal): {e}")
            state["should_use_task_decomposition"] = False
            state["task_plan"] = None
            # Don't emit error event - just fall back silently
            _record_stage_timing(state, "validate_plan", t_stage, ts_start, status="skipped")
            return state

        _record_stage_timing(state, "validate_plan", t_stage, ts_start, status="done")
        
        if logger:
            logger.log_node_completed(
                "validate_plan",
                duration_ms=round((time.time() - t_start) * 1000, 2),
                metadata={"plan_id": task_plan.plan_id},
            )
        
        return state
    except Exception as e:
        if logger:
            logger.log_node_failed("validate_plan", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise

async def execute_single_task_async(tool_name: str, task_input: Dict[str, Any]) -> Any:
    """
    Async wrapper to execute a single tool.
    Bridges between async task executor and sync tool registry.
    """
    # Extract original state for tool context
    original_state = task_input.get("original_state", {})
    
    # Run tool synchronously in thread pool to avoid blocking
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, lambda: run_tool(tool_name, original_state))
    
    return result


async def execute_task_graph_node(state: AgentState) -> AgentState:
    """
    Execute task graph with dependency management.
    For complex plans, executes tasks in parallel respecting dependencies.
    For simple requests, delegates to existing execute_tools_node.
    
    ASYNC node - properly awaits executor in FastAPI context.
    NO nested asyncio.run() — we're already in an async context.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("execute_task_graph")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()

        if not state.get("should_use_task_decomposition"):
            # Simple request - skip task graph execution
            _record_stage_timing(state, "execute_task_graph", t_stage, ts_start, status="skipped")
            return state

        plan_dict = state.get("task_plan")
        if not plan_dict:
            # Shouldn't happen, but safety check
            state["should_use_task_decomposition"] = False
            _record_stage_timing(state, "execute_task_graph", t_stage, ts_start, status="skipped")
            return state

        try:
            # Reconstruct TaskPlan
            task_plan = TaskPlan(**plan_dict)

            # Create event callback for SSE emission
            def event_callback(event_type: str, **data) -> None:
                _event(state, event_type, **data)

            # Run async executor using await (not asyncio.run() — we're already in async context)
            updated_plan = await execute_task_plan(
                plan=task_plan,
                original_state=state,
                tool_executor=execute_single_task_async,
                max_parallel_tasks=3,
                task_timeout_seconds=30.0,
                event_callback=event_callback,
            )

            # Store results back in state
            state["task_plan"] = updated_plan.dict_serializable()
            state["task_execution_results"] = {
                task.task_id: task.result
                for task in updated_plan.tasks
                if task.result is not None
            }

            # Merge task results into tool_results for compatibility
            # Map task outputs to tool outputs
            for task in updated_plan.tasks:
                if task.execution_status == ExecutionStatus.COMPLETED and task.result:
                    state["tool_results"][task.selected_tool] = task.result

            _record_stage_timing(state, "execute_task_graph", t_stage, ts_start, status="done")
            
            if logger:
                logger.log_node_completed(
                    "execute_task_graph",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    metadata={"plan_id": task_plan.plan_id, "completed": updated_plan.completed_tasks},
                )

        except Exception as e:
            # Execution error - emit event and fall through
            import logging
            logging.error(f"Task execution failed: {e}")
            _record_stage_timing(state, "execute_task_graph", t_stage, ts_start, status="error")
            if logger:
                logger.log_node_failed(
                    "execute_task_graph",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    error_message=str(e),
                )
            # Don't emit error event - let synthesize handle graceful degradation

        return state
    except Exception as e:
        if logger:
            logger.log_node_failed("execute_task_graph", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise

async def aggregate_task_results_node(state: AgentState) -> AgentState:
    """
    Aggregate results from task execution into fusion_context.
    Prepares structured data for synthesis node.
    
    ASYNC node - proper async context for FastAPI.
    """
    from ..tracing import get_trace_context, get_event_logger
    
    trace_ctx = get_trace_context()
    logger = get_event_logger() if trace_ctx else None
    
    t_start = time.time()
    if logger:
        logger.log_node_started("aggregate_task_results")
    
    try:
        t_stage = time.time()
        ts_start = datetime.now(timezone.utc).isoformat()

        if not state.get("should_use_task_decomposition"):
            _record_stage_timing(state, "aggregate_task_results", t_stage, ts_start, status="skipped")
            return state

        plan_dict = state.get("task_plan")
        task_results = state.get("task_execution_results", {})

        if not plan_dict:
            _record_stage_timing(state, "aggregate_task_results", t_stage, ts_start, status="skipped")
            return state

        try:
            task_plan = TaskPlan(**plan_dict)

            # Build structured summary of task execution
            aggregated = {
                "performed": True,
                "plan_id": task_plan.plan_id,
                "total_tasks": task_plan.total_tasks,
                "completed_tasks": task_plan.completed_tasks,
                "failed_tasks": task_plan.failed_tasks,
                "skipped_tasks": task_plan.skipped_tasks,
                "overall_status": task_plan.overall_status,
                "total_duration_ms": task_plan.total_duration_ms,
                "task_details": [
                    {
                        "task_id": t.task_id,
                        "task_name": t.task_name,
                        "task_type": t.task_type.value,
                        "status": t.execution_status.value,
                        "tool": t.selected_tool,
                        "duration_ms": t.duration_ms,
                        "error": t.error,
                        "result_summary": str(t.result)[:100] if t.result else None,
                    }
                    for t in task_plan.tasks
                ],
            }

            state["fusion_context"].update({
                "task_execution": aggregated,
            })
            
            if logger:
                logger.log_node_completed(
                    "aggregate_task_results",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    metadata={"plan_id": task_plan.plan_id, "task_count": task_plan.total_tasks},
                )

        except Exception as e:
            # Aggregation error - non-fatal
            if logger:
                logger.log_node_failed(
                    "aggregate_task_results",
                    duration_ms=round((time.time() - t_start) * 1000, 2),
                    error_message=str(e),
                )

        _record_stage_timing(state, "aggregate_task_results", t_stage, ts_start, status="done")
        return state
    except Exception as e:
        if logger:
            logger.log_node_failed("aggregate_task_results", duration_ms=round((time.time() - t_start) * 1000, 2), error_message=str(e))
        raise
