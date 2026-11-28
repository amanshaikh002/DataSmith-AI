"""
Pydantic schemas for task planning and execution.
"""
from typing import Any, Dict, List, Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict


class TaskType(str, Enum):
    """Valid task types for task decomposition."""
    EXTRACTION = "extraction"
    SUMMARIZATION = "summarization"
    QUESTION_ANSWERING = "question_answering"
    COMPARISON = "comparison"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    CODE_ANALYSIS = "code_analysis"
    SEMANTIC_RETRIEVAL = "semantic_retrieval"
    MULTIMODAL_ANALYSIS = "multimodal_analysis"
    SYNTHESIS = "synthesis"


class ExecutionStatus(str, Enum):
    """Task execution lifecycle."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class Task(BaseModel):
    """Represents a single task in an execution plan."""
    task_id: str = Field(..., description="Unique task identifier")
    task_name: str = Field(..., description="Human-readable task name")
    description: str = Field(default="", description="Task description")
    task_type: TaskType = Field(..., description="Type of task to execute")
    selected_tool: str = Field(..., description="Tool name to execute")
    dependencies: List[str] = Field(default_factory=list, description="List of task IDs this task depends on")
    input_references: Dict[str, str] = Field(
        default_factory=dict,
        description="Maps input names to task IDs or 'initial' for original inputs"
    )
    expected_output: str = Field(default="", description="Description of expected output")
    
    # Execution state
    execution_status: ExecutionStatus = Field(default=ExecutionStatus.PENDING)
    result: Optional[Any] = Field(default=None, description="Task execution result")
    error: Optional[str] = Field(default=None, description="Error message if task failed")
    start_time: Optional[float] = Field(default=None, description="Unix timestamp when task started")
    end_time: Optional[float] = Field(default=None, description="Unix timestamp when task completed")
    
    @property
    def duration_ms(self) -> Optional[float]:
        """Calculate task duration in milliseconds."""
        if self.start_time is not None and self.end_time is not None:
            return round((self.end_time - self.start_time) * 1000, 2)
        return None
    
    def dict_serializable(self) -> Dict[str, Any]:
        """Convert to dict with enum strings instead of Enum objects."""
        d = self.model_dump()
        d["task_type"] = self.task_type.value
        d["execution_status"] = self.execution_status.value
        return d


class TaskPlan(BaseModel):
    """Represents a complete execution plan."""
    plan_id: str = Field(..., description="Unique plan identifier")
    complexity_level: str = Field(
        default="simple",
        description="'simple' (single task) or 'complex' (multiple tasks)"
    )
    total_tasks: int = Field(..., description="Total number of tasks in plan")
    tasks: List[Task] = Field(description="List of tasks to execute")
    
    # Metadata
    created_at: float = Field(..., description="Unix timestamp when plan was created")
    execution_started_at: Optional[float] = Field(default=None)
    execution_completed_at: Optional[float] = Field(default=None)
    planning_duration_ms: Optional[float] = Field(default=None)
    
    # Execution summary
    completed_tasks: int = Field(default=0)
    failed_tasks: int = Field(default=0)
    skipped_tasks: int = Field(default=0)
    total_duration_ms: Optional[float] = Field(default=None)
    overall_status: str = Field(default="pending")  # pending, in_progress, completed, partial_failure, failed
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Find a task by ID."""
        return next((t for t in self.tasks if t.task_id == task_id), None)
    
    def get_pending_tasks(self) -> List[Task]:
        """Get all tasks that are still pending."""
        return [t for t in self.tasks if t.execution_status == ExecutionStatus.PENDING]
    
    def get_ready_to_run_tasks(self) -> List[Task]:
        """Get tasks whose dependencies are all satisfied."""
        ready = []
        for task in self.tasks:
            if task.execution_status != ExecutionStatus.PENDING:
                continue
            
            # Check if all dependencies are completed
            if all(
                self.get_task(dep_id) is not None and
                self.get_task(dep_id).execution_status == ExecutionStatus.COMPLETED
                for dep_id in task.dependencies
            ):
                ready.append(task)
        
        return ready
    
    def has_unmet_dependencies(self, task_id: str) -> bool:
        """Check if a task has any unmet dependencies."""
        task = self.get_task(task_id)
        if not task:
            return False
        
        for dep_id in task.dependencies:
            dep_task = self.get_task(dep_id)
            if dep_task is None or dep_task.execution_status != ExecutionStatus.COMPLETED:
                return True
        
        return False
    
    def dict_serializable(self) -> Dict[str, Any]:
        """Convert to dict with serializable enum values."""
        d = self.model_dump()
        d["tasks"] = [t.dict_serializable() for t in self.tasks]
        return d


class PlanRequest(BaseModel):
    """Request for task planning."""
    user_query: str = Field(..., description="Original user query")
    has_files: bool = Field(default=False, description="Whether files were uploaded")
    file_types: Optional[List[str]] = Field(default=None, description="Types of files uploaded")
    detected_intent: str = Field(default="", description="Pre-detected intent from intent classifier")


class PlanResponse(BaseModel):
    """Response from task planner."""
    should_decompose: bool = Field(description="Whether request requires task decomposition")
    plan: Optional[TaskPlan] = Field(default=None, description="Generated task plan if decomposition needed")
    planning_duration_ms: float = Field(description="Time taken to generate plan")
    reasoning: str = Field(default="", description="Explanation of planning decision")


class ExecutionContext(BaseModel):
    """Context maintained during task execution."""
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    plan: TaskPlan
    task_results: Dict[str, Any] = Field(default_factory=dict, description="Stores task outputs by task_id")
    original_state: Dict[str, Any] = Field(description="Original agent state for reference")
    max_parallel_tasks: int = Field(default=3, description="Maximum concurrent tasks")
