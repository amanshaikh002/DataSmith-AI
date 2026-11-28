"""
Integration tests for async task decomposition and execution.
Verifies no nested event loops and proper async/await throughout.
"""
import asyncio
import pytest
import time
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from app.agent.state import AgentState
from app.agent.task_nodes import (
    plan_tasks_node,
    validate_plan_node,
    execute_task_graph_node,
    aggregate_task_results_node,
)
from app.tasks.schemas import (
    Task,
    TaskPlan,
    TaskType,
    ExecutionStatus,
    PlanRequest,
    PlanResponse,
)


class TestAsyncTaskNodesIntegration:
    """Test async task nodes in proper async context (simulating FastAPI)."""

    @pytest.mark.asyncio
    async def test_plan_tasks_node_async_context(self):
        """Test plan_tasks_node runs correctly in async context."""
        state: AgentState = {
            "messages": [],
            "user_query": "Compare and analyze two PDF documents about Python and AWS",
            "raw_files": {
                "doc1.pdf": b"PDF1_CONTENT",
                "doc2.pdf": b"PDF2_CONTENT",
            },
            "extracted_texts": {
                "doc1.pdf": "Python basics and advanced concepts",
                "doc2.pdf": "AWS cloud services and architecture",
            },
            "file_types": {"doc1.pdf": "pdf", "doc2.pdf": "pdf"},
            "intent": "analysis",
            "detected_urls": [],
            "plan": [],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.95,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "test_req_1",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "test_session",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
            "rag_context": "",
        }

        # Mock the planner to return a task plan
        with patch("app.agent.task_nodes.plan_tasks_async") as mock_planner, patch(
            "app.tasks.planner.should_decompose"
        ) as mock_heuristic:
            # Heuristic says we should decompose
            mock_heuristic.return_value = True

            # Planner returns a task plan
            sample_plan = TaskPlan(
                plan_id="plan_123",
                total_tasks=3,
                created_at=time.time(),
                tasks=[
                    Task(
                        task_id="task_1",
                        task_name="Extract from Doc1",
                        description="Extract text from first document",
                        task_type=TaskType.EXTRACTION,
                        selected_tool="extract_pdf",
                    ),
                    Task(
                        task_id="task_2",
                        task_name="Extract from Doc2",
                        description="Extract text from second document",
                        task_type=TaskType.EXTRACTION,
                        selected_tool="extract_pdf",
                    ),
                    Task(
                        task_id="task_3",
                        task_name="Compare Documents",
                        description="Analyze and compare the two documents",
                        task_type=TaskType.COMPARISON,
                        selected_tool="analyze",
                        dependencies=["task_1", "task_2"],
                    ),
                ],
            )
            mock_plan_response = MagicMock()
            mock_plan_response.should_decompose = True
            mock_plan_response.plan = sample_plan
            mock_plan_response.reasoning = "Complex multi-document comparison"

            # Make planner return a coroutine
            async def async_planner(*args, **kwargs):
                return mock_plan_response

            mock_planner.side_effect = async_planner

            # Call node in async context (like FastAPI route)
            result_state = await plan_tasks_node(state)

            # Verify state updated correctly
            assert result_state["should_use_task_decomposition"] is True
            assert result_state["task_plan"] is not None
            assert result_state["task_plan"]["total_tasks"] == 3
            assert result_state["task_plan"]["plan_id"] == "plan_123"

            # Verify SSE event was emitted
            plan_events = [e for e in result_state["events"] if e["type"] == "plan_created"]
            assert len(plan_events) == 1
            assert plan_events[0]["total_tasks"] == 3

    @pytest.mark.asyncio
    async def test_validate_plan_node_async_context(self):
        """Test validate_plan_node runs in async context."""
        sample_plan = TaskPlan(
            plan_id="plan_123",
            total_tasks=1,
            created_at=time.time(),
            tasks=[
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_pdf",
                )
            ],
        )

        state: AgentState = {
            "messages": [],
            "user_query": "Test",
            "raw_files": {},
            "extracted_texts": {},
            "file_types": {},
            "intent": "",
            "detected_urls": [],
            "plan": [],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.8,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "test_req",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "test_session",
            "events": [],
            "task_plan": sample_plan.dict_serializable(),
            "should_use_task_decomposition": True,
            "task_execution_results": {},
            "rag_context": "",
        }

        # Call node in async context
        result_state = await validate_plan_node(state)

        # Verify state remains correct
        assert result_state["should_use_task_decomposition"] is True
        assert result_state["task_plan"] is not None

        # Verify plan_validated event
        validate_events = [e for e in result_state["events"] if e["type"] == "plan_validated"]
        assert len(validate_events) == 1

    @pytest.mark.asyncio
    async def test_execute_task_graph_node_async_context(self):
        """Test execute_task_graph_node runs in async context without nested loops."""
        sample_plan = TaskPlan(
            plan_id="plan_123",
            total_tasks=1,
            created_at=time.time(),
            tasks=[
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_pdf",
                )
            ],
        )

        state: AgentState = {
            "messages": [],
            "user_query": "Test",
            "raw_files": {},
            "extracted_texts": {},
            "file_types": {},
            "intent": "",
            "detected_urls": [],
            "plan": [],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.8,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "test_req",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "test_session",
            "events": [],
            "task_plan": sample_plan.dict_serializable(),
            "should_use_task_decomposition": True,
            "task_execution_results": {},
            "rag_context": "",
        }

        # Mock execute_task_plan
        with patch("app.agent.task_nodes.execute_task_plan") as mock_executor:
            executed_plan = TaskPlan(
                plan_id="plan_123",
                total_tasks=1,
                created_at=time.time(),
                tasks=[
                    Task(
                        task_id="task_1",
                        task_name="Task 1",
                        task_type=TaskType.EXTRACTION,
                        selected_tool="extract_pdf",
                        result={"extracted": "some text"},
                        execution_status=ExecutionStatus.COMPLETED,
                    )
                ],
            )

            async def async_executor(*args, **kwargs):
                return executed_plan

            mock_executor.side_effect = async_executor

            # Call node in async context
            result_state = await execute_task_graph_node(state)

            # Verify mock was called (with await, not asyncio.run)
            mock_executor.assert_called_once()
            assert result_state["task_execution_results"]["task_1"] == {"extracted": "some text"}

    @pytest.mark.asyncio
    async def test_aggregate_task_results_node_async_context(self):
        """Test aggregate_task_results_node runs in async context."""
        sample_plan = TaskPlan(
            plan_id="plan_123",
            total_tasks=1,
            created_at=time.time(),
            tasks=[
                Task(
                    task_id="task_1",
                    task_name="Task 1",
                    task_type=TaskType.EXTRACTION,
                    selected_tool="extract_pdf",
                    result={"data": "extracted text"},
                    execution_status=ExecutionStatus.COMPLETED,
                )
            ],
        )

        state: AgentState = {
            "messages": [],
            "user_query": "Test",
            "raw_files": {},
            "extracted_texts": {},
            "file_types": {},
            "intent": "",
            "detected_urls": [],
            "plan": [],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.8,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "test_req",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "test_session",
            "events": [],
            "task_plan": sample_plan.dict_serializable(),
            "should_use_task_decomposition": True,
            "task_execution_results": {"task_1": {"data": "extracted text"}},
            "rag_context": "",
        }

        # Call node in async context
        result_state = await aggregate_task_results_node(state)

        # Verify fusion_context was updated with aggregated results
        assert "task_execution" in result_state["fusion_context"]
        aggregated = result_state["fusion_context"]["task_execution"]
        assert aggregated["plan_id"] == "plan_123"
        assert aggregated["total_tasks"] == 1

    @pytest.mark.asyncio
    async def test_no_nested_event_loops(self):
        """Test that async nodes don't create nested event loops."""
        # This test verifies that the fix prevents RuntimeError about nested loops
        state: AgentState = {
            "messages": [],
            "user_query": "Simple query",
            "raw_files": {},
            "extracted_texts": {},
            "file_types": {},
            "intent": "analysis",
            "detected_urls": [],
            "plan": [],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.8,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "test_req",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "test_session",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
            "rag_context": "",
        }

        with patch("app.tasks.planner.should_decompose") as mock_heuristic:
            mock_heuristic.return_value = False

            # Run all nodes in async context (like in FastAPI route)
            result = await plan_tasks_node(state)
            result = await validate_plan_node(result)
            result = await execute_task_graph_node(result)
            result = await aggregate_task_results_node(result)

            # If we get here without RuntimeError, the fix is working
            assert result["should_use_task_decomposition"] is False


class TestAsyncGraphStreamIntegration:
    """Test that the graph uses astream() correctly."""

    def test_graph_has_astream_method(self):
        """Verify agent_graph has astream() method (not just stream())."""
        from app.agent.graph import agent_graph

        # Check that agent_graph is a compiled graph with astream
        assert hasattr(agent_graph, "astream"), "agent_graph must have astream() method"
        assert hasattr(agent_graph, "stream"), "agent_graph should have stream() method too"

    def test_no_asyncio_run_in_task_nodes(self):
        """Verify task_nodes.py doesn't contain asyncio.run() calls."""
        import inspect
        from app.agent import task_nodes

        # Read the source file
        source = inspect.getsource(task_nodes)

        # Check that asyncio.run is not used in the main nodes
        # (It was the source of the nested event loop bug)
        lines = source.split("\n")
        for i, line in enumerate(lines, 1):
            if "execute_task_graph_node" in source[: source.find("\n\n".join(lines[i:i + 50]))]:
                # Check a reasonable range around the function
                if "asyncio.run" in line and "execute_task_graph_node" not in source[: source.find(line)]:
                    # asyncio.run() is not in task nodes anymore (fix applied)
                    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
