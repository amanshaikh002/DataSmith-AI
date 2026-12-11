"""
Dependency-aware task execution engine with parallel execution support.
Executes tasks respecting dependencies, handles failures gracefully, and maintains isolation.
"""
import asyncio
import time
import logging
from typing import Dict, List, Any, Optional, Callable, Coroutine

from .schemas import Task, TaskPlan, ExecutionStatus, ExecutionContext
from ..tracing import get_trace_context, get_event_logger

log = logging.getLogger(__name__)


class TaskExecutor:
    """
    Dependency-aware task executor.
    
    Features:
    - Respects task dependencies
    - Executes independent tasks in parallel (bounded concurrency)
    - Isolates task failures
    - Passes previous task outputs to dependent tasks
    - Handles timeouts gracefully
    - Skips tasks with unavailable dependencies
    """
    
    def __init__(
        self,
        plan: TaskPlan,
        original_state: Dict[str, Any],
        max_parallel_tasks: int = 3,
        task_timeout_seconds: float = 30.0,
        event_callback: Optional[Callable] = None,
    ):
        """
        Initialize executor.
        
        Args:
            plan: TaskPlan with tasks to execute
            original_state: Original agent state for context
            max_parallel_tasks: Maximum concurrent tasks
            task_timeout_seconds: Timeout per task
            event_callback: Optional callback for SSE events
        """
        self.plan = plan
        self.context = ExecutionContext(
            plan=plan,
            original_state=original_state,
            max_parallel_tasks=max_parallel_tasks,
        )
        self.task_timeout = task_timeout_seconds
        self.event_callback = event_callback
        self.semaphore = asyncio.Semaphore(max_parallel_tasks)
    
    def emit_event(self, event_type: str, **data) -> None:
        """Emit SSE event if callback configured."""
        if self.event_callback:
            self.event_callback(event_type, **data)
    
    def _get_task_input(self, task: Task) -> Dict[str, Any]:
        """
        Construct input for a task from its dependencies and original state.
        """
        task_input = {
            "original_state": self.context.original_state,
            "dependencies": {},
        }
        
        # Add outputs from dependent tasks
        for input_name, input_ref in task.input_references.items():
            if input_ref == "initial":
                # Reference original state - available implicitly
                pass
            elif input_ref.startswith("task_"):
                # Reference previous task output
                dep_task = self.plan.get_task(input_ref)
                if dep_task and dep_task.result is not None:
                    task_input["dependencies"][input_name] = dep_task.result
        
        return task_input
    
    def _has_unmet_dependencies(self, task: Task) -> bool:
        """Check if task has unmet dependencies (failed or missing)."""
        for dep_id in task.dependencies:
            dep_task = self.plan.get_task(dep_id)
            if dep_task is None:
                return True  # Unknown dependency
            if dep_task.execution_status == ExecutionStatus.FAILED:
                return True  # Dependency failed
            if dep_task.execution_status == ExecutionStatus.SKIPPED:
                return True  # Dependency was skipped
        
        return False
    
    async def execute_task(
        self,
        task: Task,
        tool_executor: Callable[[str, Dict[str, Any]], Coroutine],
    ) -> None:
        """
        Execute a single task with dependency handling and isolation.
        Updates task status and result in-place.
        """
        async with self.semaphore:
            task.execution_status = ExecutionStatus.RUNNING
            task.start_time = time.time()
            t_start = time.time()
            
            trace_ctx = get_trace_context()
            logger = get_event_logger() if trace_ctx else None
            
            if logger:
                logger.log_task_started(
                    task_id=task.task_id,
                    task_name=task.task_name,
                    metadata={"tool": task.selected_tool, "task_type": task.task_type.value},
                )
            
            self.emit_event(
                "task_started",
                task_id=task.task_id,
                task_name=task.task_name,
            )
            
            try:
                # Check unmet dependencies before execution
                if self._has_unmet_dependencies(task):
                    task.execution_status = ExecutionStatus.SKIPPED
                    task.end_time = time.time()
                    task.error = "Unmet dependencies"
                    
                    if logger:
                        logger.log_task_skipped(
                            task_id=task.task_id,
                            task_name=task.task_name,
                            reason="Unmet dependencies",
                        )
                    
                    self.emit_event(
                        "task_skipped",
                        task_id=task.task_id,
                        task_name=task.task_name,
                        reason="Previous task failed or was skipped",
                    )
                    return
                
                # Prepare input
                task_input = self._get_task_input(task)
                
                # Execute with timeout
                try:
                    result = await asyncio.wait_for(
                        tool_executor(task.selected_tool, task_input),
                        timeout=self.task_timeout,
                    )
                    
                    task.result = result
                    task.execution_status = ExecutionStatus.COMPLETED
                    
                    if logger:
                        logger.log_task_completed(
                            task_id=task.task_id,
                            task_name=task.task_name,
                            duration_ms=round((time.time() - t_start) * 1000, 2),
                            metadata={"tool": task.selected_tool},
                        )
                    
                    self.emit_event(
                        "task_completed",
                        task_id=task.task_id,
                        task_name=task.task_name,
                        duration_ms=task.duration_ms,
                        result_summary=self._summarize_result(result),
                    )
                    
                except asyncio.TimeoutError:
                    task.execution_status = ExecutionStatus.FAILED
                    task.error = f"Task timeout after {self.task_timeout}s"
                    
                    if logger:
                        logger.log_task_failed(
                            task_id=task.task_id,
                            task_name=task.task_name,
                            duration_ms=round((time.time() - t_start) * 1000, 2),
                            error_message=task.error,
                        )
                    
                    self.emit_event(
                        "task_failed",
                        task_id=task.task_id,
                        task_name=task.task_name,
                        error_category="timeout",
                    )
                
            except Exception as e:
                task.execution_status = ExecutionStatus.FAILED
                task.error = str(e)
                
                if logger:
                    logger.log_task_failed(
                        task_id=task.task_id,
                        task_name=task.task_name,
                        duration_ms=round((time.time() - t_start) * 1000, 2),
                        error_message=str(e),
                    )
                
                self.emit_event(
                    "task_failed",
                    task_id=task.task_id,
                    task_name=task.task_name,
                    error_category="execution_error",
                )
                
                log.error(f"Task {task.task_id} failed: {e}")
            
            finally:
                task.end_time = time.time()
    
    async def execute_plan_async(
        self,
        tool_executor: Callable[[str, Dict[str, Any]], Coroutine],
    ) -> None:
        """
        Execute the entire plan respecting dependencies.
        
        Algorithm:
        1. Find all ready tasks (dependencies satisfied)
        2. Execute up to max_parallel_tasks concurrently
        3. Repeat until all tasks processed or execution halted
        """
        trace_ctx = get_trace_context()
        logger = get_event_logger() if trace_ctx else None
        
        self.plan.execution_started_at = time.time()
        self.plan.overall_status = "in_progress"
        
        self.emit_event(
            "plan_started",
            plan_id=self.plan.plan_id,
            total_tasks=self.plan.total_tasks,
        )
        
        while True:
            # Find tasks ready to run
            ready_tasks = self.plan.get_ready_to_run_tasks()
            
            if not ready_tasks:
                # Check if we're done
                pending = self.plan.get_pending_tasks()
                if not pending:
                    break
                
                # Still have pending tasks but none ready = deadlock (shouldn't happen)
                log.warning("Deadlock detected: pending tasks but none ready")
                for task in pending:
                    task.execution_status = ExecutionStatus.SKIPPED
                    task.error = "Skipped due to deadlock in dependency chain"
                break
            
            # Execute ready tasks concurrently
            tasks_to_run = ready_tasks
            await asyncio.gather(
                *[self.execute_task(task, tool_executor) for task in tasks_to_run]
            )
        
        # Update summary
        self.plan.execution_completed_at = time.time()
        self.plan.total_duration_ms = (
            (self.plan.execution_completed_at - self.plan.execution_started_at) * 1000
        )
        
        # Count results
        completed = sum(1 for t in self.plan.tasks if t.execution_status == ExecutionStatus.COMPLETED)
        failed = sum(1 for t in self.plan.tasks if t.execution_status == ExecutionStatus.FAILED)
        skipped = sum(1 for t in self.plan.tasks if t.execution_status == ExecutionStatus.SKIPPED)
        
        self.plan.completed_tasks = completed
        self.plan.failed_tasks = failed
        self.plan.skipped_tasks = skipped
        
        # Determine overall status
        if failed == 0 and skipped == 0:
            self.plan.overall_status = "completed"
        elif failed == 0:
            self.plan.overall_status = "partial_failure"  # Some skipped but none failed
        else:
            self.plan.overall_status = "partial_failure"  # Some failed or skipped
        
        if logger:
            logger.log_event(
                "PLAN_COMPLETED",
                component_name="task_executor",
                duration_ms=round(self.plan.total_duration_ms, 2),
                status="success" if failed == 0 else "partial",
                metadata={
                    "plan_id": self.plan.plan_id,
                    "total_tasks": self.plan.total_tasks,
                    "completed_tasks": completed,
                    "failed_tasks": failed,
                    "skipped_tasks": skipped,
                    "overall_status": self.plan.overall_status,
                },
            )
        
        self.emit_event(
            "plan_completed",
            plan_id=self.plan.plan_id,
            total_tasks=self.plan.total_tasks,
            completed_tasks=completed,
            failed_tasks=failed,
            skipped_tasks=skipped,
            total_duration_ms=round(self.plan.total_duration_ms, 2),
            overall_status=self.plan.overall_status,
        )
    
    def _summarize_result(self, result: Any, max_len: int = 200) -> str:
        """Create a brief summary of a task result."""
        if result is None:
            return "No result"
        
        if isinstance(result, str):
            return result[:max_len] + "..." if len(result) > max_len else result
        
        if isinstance(result, dict):
            # Try to extract a summary field
            if "summary" in result:
                summary = result["summary"]
                return summary[:max_len] + "..." if len(str(summary)) > max_len else str(summary)
            if "result" in result:
                result_str = str(result["result"])
                return result_str[:max_len] + "..." if len(result_str) > max_len else result_str
            # Just convert to string
            result_str = str(result)
            return result_str[:max_len] + "..." if len(result_str) > max_len else result_str
        
        result_str = str(result)
        return result_str[:max_len] + "..." if len(result_str) > max_len else result_str


async def execute_task_plan(
    plan: TaskPlan,
    original_state: Dict[str, Any],
    tool_executor: Callable[[str, Dict[str, Any]], Coroutine],
    max_parallel_tasks: int = 3,
    task_timeout_seconds: float = 30.0,
    event_callback: Optional[Callable] = None,
) -> TaskPlan:
    """
    Execute a task plan with dependency management.
    
    Args:
        plan: TaskPlan to execute
        original_state: Original agent state
        tool_executor: Async function(tool_name, task_input) -> result
        max_parallel_tasks: Max concurrent tasks
        task_timeout_seconds: Timeout per task
        event_callback: Optional SSE event callback
    
    Returns:
        Updated TaskPlan with execution results
    """
    executor = TaskExecutor(
        plan=plan,
        original_state=original_state,
        max_parallel_tasks=max_parallel_tasks,
        task_timeout_seconds=task_timeout_seconds,
        event_callback=event_callback,
    )
    
    await executor.execute_plan_async(tool_executor)
    
    return executor.plan
