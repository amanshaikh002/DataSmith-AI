"""
Task decomposition and execution module for INFERA AI Phase 2.

Provides:
- Intelligent task planning from complex user requests
- Dependency-aware task execution with parallel execution
- Task lifecycle management and error handling
"""

from .schemas import (
    Task,
    TaskPlan,
    TaskType,
    ExecutionStatus,
    PlanRequest,
    PlanResponse,
    ExecutionContext,
)
from .planner import plan_tasks_async, PlanRequest, validate_plan
from .executor import TaskExecutor, execute_task_plan

__all__ = [
    "Task",
    "TaskPlan",
    "TaskType",
    "ExecutionStatus",
    "PlanRequest",
    "PlanResponse",
    "ExecutionContext",
    "plan_tasks_async",
    "validate_plan",
    "TaskExecutor",
    "execute_task_plan",
]
