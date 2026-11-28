"""
Tests for Phase 2 Task Decomposition and Execution.
"""
import asyncio
import pytest
from app.tasks.schemas import Task, TaskPlan, TaskType, ExecutionStatus, PlanRequest
from app.tasks.planner import should_decompose, validate_plan, create_task_plan
from app.tasks.executor import TaskExecutor


class TestTaskSchema:
    """Test task schema validation."""
    
    def test_task_creation(self):
        """Test creating a task."""
        task = Task(
            task_id="task_1",
            task_name="Extract Text",
            description="Extract text from PDF",
            task_type=TaskType.EXTRACTION,
            selected_tool="extract_text",
        )
        assert task.task_id == "task_1"
        assert task.execution_status == ExecutionStatus.PENDING
        assert task.duration_ms is None
    
    def test_task_duration_calculation(self):
        """Test task duration calculation."""
        import time
        task = Task(
            task_id="task_1",
            task_name="Test",
            task_type=TaskType.EXTRACTION,
            selected_tool="extract_text",
        )
        task.start_time = time.time()
        task.end_time = task.start_time + 1.5
        assert task.duration_ms is not None
        assert 1400 <= task.duration_ms <= 1600  # Approximately 1500ms
    
    def test_task_plan_creation(self):
        """Test creating a task plan."""
        tasks = [
            Task(
                task_id="task_1",
                task_name="Extract A",
                task_type=TaskType.EXTRACTION,
                selected_tool="extract_text",
            ),
            Task(
                task_id="task_2",
                task_name="Extract B",
                task_type=TaskType.EXTRACTION,
                selected_tool="extract_text",
            ),
        ]
        
        plan = TaskPlan(
            plan_id="plan_1",
            total_tasks=len(tasks),
            tasks=tasks,
            created_at=1234567890.0,
        )
        
        assert plan.plan_id == "plan_1"
        assert plan.total_tasks == 2
        assert len(plan.tasks) == 2
        assert plan.overall_status == "pending"
    
    def test_task_plan_get_task(self):
        """Test retrieving a task from plan."""
        task1 = Task(
            task_id="task_1",
            task_name="Task 1",
            task_type=TaskType.EXTRACTION,
            selected_tool="extract_text",
        )
        plan = TaskPlan(
            plan_id="plan_1",
            total_tasks=1,
            tasks=[task1],
            created_at=1234567890.0,
        )
        
        assert plan.get_task("task_1") == task1
        assert plan.get_task("task_999") is None


class TestPlanValidation:
    """Test plan validation."""
    
    def test_validate_plan_no_tasks(self):
        """Test validating plan with no tasks."""
        is_valid, error = validate_plan({})
        assert is_valid is True
        assert error is None
    
    def test_validate_plan_duplicate_ids(self):
        """Test detecting duplicate task IDs."""
        plan_data = {
            "tasks": [
                {"task_id": "task_1", "task_name": "Task 1", "task_type": "extraction", "selected_tool": "extract_text"},
                {"task_id": "task_1", "task_name": "Task 2", "task_type": "extraction", "selected_tool": "extract_text"},
            ]
        }
        is_valid, error = validate_plan(plan_data)
        assert is_valid is False
        assert "Duplicate" in str(error)
    
    def test_validate_plan_self_dependency(self):
        """Test detecting self-dependencies."""
        plan_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Task 1",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": ["task_1"],
                }
            ]
        }
        is_valid, error = validate_plan(plan_data)
        assert is_valid is False
        assert "self" in str(error).lower()
    
    def test_validate_plan_unknown_dependency(self):
        """Test detecting unknown dependencies."""
        plan_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Task 1",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": ["task_999"],
                }
            ]
        }
        is_valid, error = validate_plan(plan_data)
        assert is_valid is False
        assert "unknown" in str(error).lower()
    
    def test_validate_plan_circular_dependency(self):
        """Test detecting circular dependencies."""
        plan_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Task 1",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": ["task_2"],
                },
                {
                    "task_id": "task_2",
                    "task_name": "Task 2",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": ["task_1"],
                },
            ]
        }
        is_valid, error = validate_plan(plan_data)
        assert is_valid is False
        assert "circular" in str(error).lower()
    
    def test_validate_plan_valid(self):
        """Test validating a valid plan."""
        plan_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Extract A",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                },
                {
                    "task_id": "task_2",
                    "task_name": "Compare",
                    "task_type": "comparison",
                    "selected_tool": "compare_content",
                    "dependencies": ["task_1"],
                },
            ]
        }
        is_valid, error = validate_plan(plan_data)
        assert is_valid is True
        assert error is None


class TestPlanDecomposition:
    """Test plan decomposition heuristics."""
    
    def test_should_not_decompose_simple_query(self):
        """Test that simple queries don't decompose."""
        request = PlanRequest(
            user_query="Summarize this document",
            has_files=True,
            file_types=["pdf"],
            detected_intent="summarize",
        )
        assert should_decompose(request) is False
    
    def test_should_decompose_multi_file_comparison(self):
        """Test that multi-file comparisons decompose."""
        request = PlanRequest(
            user_query="Compare these documents and find differences",
            has_files=True,
            file_types=["pdf", "pdf"],
            detected_intent="compare",
        )
        assert should_decompose(request) is True
    
    def test_should_decompose_multimodal(self):
        """Test that multimodal requests decompose."""
        request = PlanRequest(
            user_query="Analyze the PDF and compare with the image",
            has_files=True,
            file_types=["pdf", "image"],
            detected_intent="compare",
        )
        assert should_decompose(request) is True


class TestTaskExecution:
    """Test task execution engine."""
    
    def test_execute_independent_tasks_in_parallel(self):
        """Test that independent tasks execute in parallel."""
        import time
        
        async def run_test():
            tasks = [
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_text",
                ),
                Task(
                    task_id="task_2",
                    task_name="Task 2",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_text",
                ),
            ]
            
            plan = TaskPlan(
                plan_id="plan_1",
                total_tasks=2,
                tasks=tasks,
                created_at=time.time(),
            )
            
            # Mock tool executor that sleeps to simulate work
            async def mock_executor(tool_name: str, task_input: dict):
                await asyncio.sleep(0.1)
                return {"result": "success"}
            
            executor = TaskExecutor(
                plan=plan,
                original_state={"query": "test"},
                max_parallel_tasks=2,
            )
            
            start_time = time.time()
            await executor.execute_plan_async(mock_executor)
            total_time = time.time() - start_time
            
            # Should take ~0.1s for parallel execution, not 0.2s for sequential
            assert total_time < 0.25
            assert all(t.execution_status == ExecutionStatus.COMPLETED for t in plan.tasks)
        
        # Run async test
        asyncio.run(run_test())
    
    def test_execute_dependent_tasks_sequentially(self):
        """Test that dependent tasks wait for prerequisites."""
        import time
        
        async def run_test():
            tasks = [
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_text",
                ),
                Task(
                    task_id="task_2",
                    task_name="Task 2",
                    task_type=TaskType.COMPARISON,
                    selected_tool="compare_content",
                    dependencies=["task_1"],
                ),
            ]
            
            plan = TaskPlan(
                plan_id="plan_1",
                total_tasks=2,
                tasks=tasks,
                created_at=time.time(),
            )
            
            execution_order = []
            
            async def mock_executor(tool_name: str, task_input: dict):
                task_id = None
                # Find which task is running
                for t in plan.tasks:
                    if t.execution_status == ExecutionStatus.RUNNING:
                        task_id = t.task_id
                        break
                execution_order.append(task_id)
                return {"result": "success"}
            
            executor = TaskExecutor(
                plan=plan,
                original_state={"query": "test"},
            )
            
            await executor.execute_plan_async(mock_executor)
            
            # task_1 should execute before task_2
            assert execution_order[0] == "task_1"
            assert execution_order[1] == "task_2"
            assert all(t.execution_status == ExecutionStatus.COMPLETED for t in plan.tasks)
        
        asyncio.run(run_test())
    
    def test_skip_tasks_when_dependency_fails(self):
        """Test that tasks are skipped when dependencies fail."""
        import time
        
        async def run_test():
            tasks = [
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_text",
                ),
                Task(
                    task_id="task_2",
                    task_name="Task 2",
                    task_type=TaskType.COMPARISON,
                    selected_tool="compare_content",
                    dependencies=["task_1"],
                ),
            ]
            
            plan = TaskPlan(
                plan_id="plan_1",
                total_tasks=2,
                tasks=tasks,
                created_at=time.time(),
            )
            
            call_count = 0
            
            async def mock_executor(tool_name: str, task_input: dict):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    # First task (task_1) fails
                    raise Exception("Task 1 failed")
                return {"result": "success"}
            
            executor = TaskExecutor(
                plan=plan,
                original_state={"query": "test"},
            )
            
            await executor.execute_plan_async(mock_executor)
            
            # Only one task should have been attempted
            assert call_count == 1
            # task_1 should be failed
            assert plan.tasks[0].execution_status == ExecutionStatus.FAILED
            # task_2 should be skipped
            assert plan.tasks[1].execution_status == ExecutionStatus.SKIPPED
        
        asyncio.run(run_test())


class TestPlanCreation:
    """Test plan creation from response data."""
    
    def test_create_task_plan_from_response(self):
        """Test creating a TaskPlan from LLM response."""
        response_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Extract Document A",
                    "description": "Extract text",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": [],
                    "input_references": {},
                    "expected_output": "Text content",
                },
                {
                    "task_id": "task_2",
                    "task_name": "Extract Document B",
                    "description": "Extract text",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                    "dependencies": [],
                    "input_references": {},
                    "expected_output": "Text content",
                },
                {
                    "task_id": "task_3",
                    "task_name": "Compare",
                    "description": "Compare documents",
                    "task_type": "comparison",
                    "selected_tool": "compare_content",
                    "dependencies": ["task_1", "task_2"],
                    "input_references": {"doc_a": "task_1", "doc_b": "task_2"},
                    "expected_output": "Comparison results",
                },
            ]
        }
        
        plan = create_task_plan(response_data)
        assert plan is not None
        assert plan.total_tasks == 3
        assert len(plan.tasks) == 3
        assert plan.complexity_level == "complex"
    
    def test_create_task_plan_handles_invalid_tasks(self):
        """Test that invalid tasks are skipped."""
        response_data = {
            "tasks": [
                {
                    "task_id": "task_1",
                    "task_name": "Task 1",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                },
                {
                    # Missing task_id - should be skipped
                    "task_name": "Invalid",
                    "task_type": "extraction",
                    "selected_tool": "extract_text",
                },
            ]
        }
        
        plan = create_task_plan(response_data)
        assert plan is not None
        assert plan.total_tasks == 1
        assert plan.tasks[0].task_id == "task_1"


if __name__ == "__main__":
    # Run tests with: pytest tests/test_task_decomposition.py -v
    pytest.main([__file__, "-v"])
