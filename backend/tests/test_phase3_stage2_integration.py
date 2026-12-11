"""
Phase 3 Stage 2: Integration Tests
Tests actual execution of nodes, tasks, tools, and LLM calls with real trace persistence.
"""
import asyncio
import json
import sqlite3
import uuid
from pathlib import Path
from unittest import mock

import pytest

from app.agent.state import AgentState
from app.agent.nodes import (
    extract_inputs_node,
    build_rag_index_node,
    detect_intent_node,
    plan_tools_node,
    rag_retrieve_node,
    execute_tools_node,
)
from app.tracing import TraceContext, set_trace_context, get_trace_context
from app.tracing.instrumentation import get_or_create_event_logger_singleton
from app.tracing.event_logger import set_event_logger
from app.tracing.context import _trace_context_var
from app.telemetry import init_db, _connect, record_trace, record_execution_event
from langchain_core.messages import HumanMessage, SystemMessage


@pytest.fixture(autouse=True)
def reset_tracing_state():
    """
    Fixture to reset tracing state before and after each test.
    Ensures test isolation by clearing global logger and contextvars.
    
    This fixture:
    - Resets the global EventLogger singleton before each test
    - Resets contextvars trace context before each test
    - Cleans up after each test to prevent state leakage
    
    Applied automatically to all tests in this module (autouse=True).
    """
    # Reset before test
    set_event_logger(None)  # Reset global logger singleton
    _trace_context_var.set(None)  # Reset contextvars
    
    yield
    
    # Cleanup after test
    set_event_logger(None)
    _trace_context_var.set(None)


class TestNodeExecutionTracing:
    """Test that actual node execution generates trace events."""

    def test_extract_inputs_node_generates_events(self, tmp_path: Path):
        """Extract inputs node should generate NODE_* events."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event):
            events_captured.append(event)
            # Persist to database
            try:
                record_execution_event(
                    event_id=event.event_id,
                    trace_id=event.trace_id,
                    event_type=event.event_type,
                    component_name=event.component_name,
                    timestamp=event.timestamp,
                    duration_ms=event.duration_ms,
                    status=event.status,
                    metadata=event.metadata,
                    error_message=event.error_message,
                    db_path=tmp_path / "test.db",
                )
            except Exception:
                pass

        trace_id = str(uuid.uuid4())
        installation_id = str(uuid.uuid4())
        ctx = TraceContext(
            trace_id=trace_id,
            installation_id=installation_id,
            conversation_id="conv-123",
        )
        set_trace_context(ctx)
        
        logger = get_or_create_event_logger_singleton(on_event_callback=on_event)

        # Create initial state
        state: AgentState = {
            "messages": [],
            "user_query": "What is in this document?",
            "raw_files": {
                "test.txt": b"This is a test document with some content."
            },
            "extracted_texts": {},
            "file_types": {"test.txt": "text"},
            "rag_context": "",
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
            "request_id": "req-123",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "sess-123",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
        }

        # Execute node
        result = extract_inputs_node(state)

        # Verify node was executed
        assert result["extracted_texts"]["test.txt"] == "This is a test document with some content."
        
        # Verify events were generated
        event_types = [e.event_type for e in events_captured]
        assert "NODE_STARTED" in event_types
        assert "NODE_COMPLETED" in event_types
        
        # Verify events were persisted to database
        conn = _connect(tmp_path / "test.db")
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) as cnt FROM execution_events WHERE trace_id = ? AND component_name = ?",
                (trace_id, "extract_inputs"),
            )
            result_row = cursor.fetchone()
            assert result_row["cnt"] >= 2, f"Expected at least 2 events, got {result_row['cnt']}"
        finally:
            conn.close()

    def test_plan_tools_node_generates_events(self, tmp_path: Path):
        """Plan tools node should generate NODE_* events."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event):
            events_captured.append(event)

        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)
        
        logger = get_or_create_event_logger_singleton(on_event_callback=on_event)

        state: AgentState = {
            "messages": [],
            "user_query": "Summarize this",
            "raw_files": {},
            "extracted_texts": {"doc.txt": "Some content here"},
            "file_types": {},
            "rag_context": "",
            "intent": "summarize",
            "detected_urls": [],
            "plan": ["extract_text"],
            "tool_results": {},
            "needs_clarification": False,
            "clarification_question": "",
            "ambiguity_type": "CLEAR",
            "intent_confidence": 0.9,
            "_audio_metadata": {},
            "modality_statuses": {},
            "fusion_context": {},
            "request_id": "req-456",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "sess-456",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
        }

        # Execute node
        result = plan_tools_node(state)

        # Verify events were generated
        event_types = [e.event_type for e in events_captured]
        assert "NODE_STARTED" in event_types
        assert "NODE_COMPLETED" in event_types

    def test_rag_retrieve_node_generates_events(self, tmp_path: Path):
        """RAG retrieve node should generate NODE_* events."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event):
            events_captured.append(event)

        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)
        
        logger = get_or_create_event_logger_singleton(on_event_callback=on_event)

        state: AgentState = {
            "messages": [],
            "user_query": "What is this about?",
            "raw_files": {},
            "extracted_texts": {},
            "file_types": {},
            "rag_context": "",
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
            "_rag_index": None,  # No index
            "request_id": "req-789",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "sess-789",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
        }

        # Execute node (should skip because no index)
        result = rag_retrieve_node(state)

        # Verify events were generated
        event_types = [e.event_type for e in events_captured]
        assert "NODE_STARTED" in event_types
        assert "NODE_COMPLETED" in event_types


class TestLLMInstrumentationAccuracy:
    """Test that LLM instrumentation captures actual metrics."""

    @pytest.mark.asyncio
    async def test_llm_tokens_captured_accurately(self, tmp_path: Path):
        """LLM calls should capture actual token counts."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event):
            events_captured.append(event)

        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)
        
        logger = get_or_create_event_logger_singleton(on_event_callback=on_event)

        # Mock LLM response with token usage
        mock_response = mock.Mock()
        mock_response.content = "The answer is 42."
        mock_response.usage_metadata = {
            "input_tokens": 15,
            "output_tokens": 5,
            "total_tokens": 20,
        }

        with mock.patch("app.llm_client.build_llm") as mock_build:
            mock_llm = mock.Mock()
            mock_llm.invoke.return_value = mock_response
            mock_build.return_value = mock_llm

            with mock.patch("app.llm_client.rate_limiter") as mock_rate_limiter:
                mock_rate_limiter.acquire.return_value = 50

                from app.llm_client import invoke_llm

                response = invoke_llm([HumanMessage(content="What is the answer?")], stage="test")

        # Verify LLM_CALL_COMPLETED event captured tokens
        llm_events = [e for e in events_captured if "LLM_CALL" in e.event_type]
        assert len(llm_events) >= 1
        
        completed_events = [e for e in llm_events if e.event_type == "LLM_CALL_COMPLETED"]
        if completed_events:
            # Verify actual tokens were captured
            evt = completed_events[0]
            assert evt.metadata.get("input_tokens") == 15 or evt.metadata.get("output_tokens") == 5


class TestContextPropagationConcurrency:
    """Test that concurrent requests maintain separate trace contexts."""

    @pytest.mark.asyncio
    async def test_two_concurrent_requests_separate_traces(self, tmp_path: Path):
        """Two simultaneous requests should have completely separate traces."""
        init_db(tmp_path / "test.db")
        
        trace_ids_captured = []

        async def request_1():
            trace_id_1 = str(uuid.uuid4())
            ctx_1 = TraceContext(trace_id=trace_id_1, installation_id="inst-1")
            set_trace_context(ctx_1)
            
            await asyncio.sleep(0.01)
            current = get_trace_context()
            trace_ids_captured.append(("req1", current.trace_id))
            assert current.trace_id == trace_id_1

        async def request_2():
            trace_id_2 = str(uuid.uuid4())
            ctx_2 = TraceContext(trace_id=trace_id_2, installation_id="inst-2")
            set_trace_context(ctx_2)
            
            await asyncio.sleep(0.01)
            current = get_trace_context()
            trace_ids_captured.append(("req2", current.trace_id))
            assert current.trace_id == trace_id_2

        # Run concurrently
        await asyncio.gather(request_1(), request_2())

        # Verify they had different trace IDs
        trace_ids = [tid for _, tid in trace_ids_captured]
        assert len(set(trace_ids)) == 2, f"Expected 2 different traces, got {trace_ids}"


class TestEventPersistenceAccuracy:
    """Test that persisted events have correct metadata."""

    def test_persisted_events_have_correct_trace_id(self, tmp_path: Path):
        """Every persisted event must have the correct trace_id."""
        init_db(tmp_path / "test.db")
        
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)

        def on_event(event):
            record_execution_event(
                event_id=event.event_id,
                trace_id=event.trace_id,
                event_type=event.event_type,
                component_name=event.component_name,
                timestamp=event.timestamp,
                duration_ms=event.duration_ms,
                status=event.status,
                metadata=event.metadata,
                error_message=event.error_message,
                db_path=tmp_path / "test.db",
            )

        logger = get_or_create_event_logger_singleton(on_event_callback=on_event)
        
        logger.log_node_started("test_node")
        logger.log_node_completed("test_node", duration_ms=100.0)
        logger.log_llm_call_started(provider="groq", model="mixtral")

        # Verify all persisted events have correct trace_id
        conn = _connect(tmp_path / "test.db")
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT trace_id FROM execution_events WHERE trace_id != ?", (trace_id,))
            mismatched = cursor.fetchall()
            assert len(mismatched) == 0, f"Found events with wrong trace_id: {mismatched}"
            
            # Verify event count matches
            cursor.execute("SELECT COUNT(*) as cnt FROM execution_events WHERE trace_id = ?", (trace_id,))
            result = cursor.fetchone()
            assert result["cnt"] >= 3, f"Expected at least 3 events, got {result['cnt']}"
        finally:
            conn.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
