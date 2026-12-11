"""
Test Phase 3 Stage 2: Instrumentation
Tests LangGraph nodes, Phase 2 tasks, LLM calls, and tool execution tracing.
"""
import asyncio
import json
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

from app.tracing import TraceContext, set_trace_context, get_trace_context
from app.tracing.event_logger import EventLogger, EventType, Event
from app.tracing.instrumentation import (
    ExecutionTimer,
    safe_summarize_obj,
    get_or_create_event_logger_singleton,
)
from app.telemetry import init_db, _connect, record_execution_event


class TestExecutionTimer:
    """Test ExecutionTimer context manager."""

    def test_measures_duration(self):
        """Should measure elapsed time."""
        with ExecutionTimer("test_op") as timer:
            time.sleep(0.01)  # 10ms
        
        assert timer.duration_ms is not None
        assert timer.duration_ms >= 10.0
        assert timer.ts_start is not None

    def test_captures_timestamp(self):
        """Should capture ISO timestamp."""
        with ExecutionTimer("test") as timer:
            pass
        
        assert timer.ts_start is not None
        # Verify ISO format
        dt = datetime.fromisoformat(timer.ts_start)
        assert dt.tzinfo is not None


class TestSafeSummarize:
    """Test safe object summarization."""

    def test_summarize_string(self):
        """Should truncate long strings."""
        long_str = "x" * 500
        result = safe_summarize_obj(long_str, max_len=200)
        assert "..." in result
        assert len(result) < 300

    def test_summarize_dict(self):
        """Should hide secret keys."""
        d = {
            "api_key": "sk_123456",
            "password": "secret",
            "normal_field": "value",
        }
        result = safe_summarize_obj(d)
        assert "api_key" not in result or "<" in result
        assert "secret" not in result

    def test_summarize_none(self):
        """Should handle None."""
        assert safe_summarize_obj(None) == "(None)"

    def test_summarize_numbers(self):
        """Should handle primitives."""
        assert safe_summarize_obj(42) == "42"
        assert safe_summarize_obj(3.14) == "3.14"
        assert safe_summarize_obj(True) == "True"


class TestEventLoggerCallback:
    """Test event logger with database callback."""

    def test_event_logger_with_callback(self, tmp_path: Path):
        """Should call callback on event logging."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event: Event):
            events_captured.append(event)

        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        logger = EventLogger(on_event=on_event)
        logger.log_node_started("test_node", metadata={"key": "value"})

        assert len(events_captured) == 1
        assert events_captured[0].event_type == EventType.NODE_STARTED.value

    def test_event_logger_singleton(self, tmp_path: Path):
        """Should get or create event logger singleton."""
        init_db(tmp_path / "test.db")
        
        events = []

        def callback(event):
            events.append(event)

        logger1 = get_or_create_event_logger_singleton(on_event_callback=callback)
        logger2 = get_or_create_event_logger_singleton()

        assert logger1 is logger2  # Same instance


class TestLLMCallTracing:
    """Test LLM call tracing in invoke_llm."""

    @pytest.mark.asyncio
    async def test_llm_call_starts_and_completes(self, tmp_path: Path):
        """Should trace LLM calls with timing and tokens."""
        init_db(tmp_path / "test.db")
        
        events_captured = []

        def on_event(event):
            events_captured.append(event)

        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        logger = EventLogger(on_event=on_event)
        from app.tracing import set_event_logger
        set_event_logger(logger)

        # Mock LLM response
        mock_response = mock.Mock()
        mock_response.content = "test response"
        mock_response.usage_metadata = {
            "input_tokens": 10,
            "output_tokens": 20,
            "total_tokens": 30,
        }

        with mock.patch("app.llm_client.build_llm") as mock_build:
            mock_llm = mock.Mock()
            mock_llm.invoke.return_value = mock_response
            mock_build.return_value = mock_llm

            with mock.patch("app.llm_client.rate_limiter") as mock_rate_limiter:
                mock_rate_limiter.acquire.return_value = 50  # wait_ms

                from app.llm_client import invoke_llm
                from langchain_core.messages import HumanMessage

                # Call LLM
                response = invoke_llm([HumanMessage(content="test")], stage="test_stage")

                assert response is not None

        # Verify events were logged
        assert len(events_captured) >= 1  # At least one event


class TestNodeTracing:
    """Test node execution tracing."""

    def test_node_timing_captured(self):
        """Should capture node start and completion."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)  # Set for this test only

        # Simulate node execution
        logger.log_node_started("test_node")
        time.sleep(0.01)  # Simulate work
        logger.log_node_completed("test_node", duration_ms=10.5)

        assert len(events_captured) >= 2
        assert events_captured[0].event_type == EventType.NODE_STARTED.value
        assert events_captured[1].event_type == EventType.NODE_COMPLETED.value
        assert events_captured[1].duration_ms == 10.5

    def test_node_failure_captured(self):
        """Should capture node failures."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        logger.log_node_started("test_node")
        logger.log_node_failed("test_node", duration_ms=5.0, error_message="Timeout error")

        assert len(events_captured) >= 2
        assert events_captured[1].event_type == EventType.NODE_FAILED.value
        assert events_captured[1].error_message == "Timeout error"


class TestTaskTracing:
    """Test Phase 2 task execution tracing."""

    def test_task_lifecycle(self):
        """Should trace task through lifecycle."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        task_id = str(uuid.uuid4())
        logger.log_task_started(task_id, "Extract Text")
        time.sleep(0.005)
        logger.log_task_completed(task_id, "Extract Text", duration_ms=5.0)

        event_types = [e.event_type for e in events_captured]
        assert EventType.TASK_STARTED.value in event_types
        assert EventType.TASK_COMPLETED.value in event_types

    def test_task_failure(self):
        """Should trace task failure."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        task_id = str(uuid.uuid4())
        logger.log_task_started(task_id, "Analyze PDF")
        logger.log_task_failed(task_id, "Analyze PDF", duration_ms=10.0, error_message="PDF corrupted")

        event_types = [e.event_type for e in events_captured]
        assert EventType.TASK_FAILED.value in event_types

    def test_task_skipped(self):
        """Should trace skipped tasks."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        task_id = str(uuid.uuid4())
        logger.log_task_skipped(task_id, "Compare", reason="Dependency failed")

        event_types = [e.event_type for e in events_captured]
        assert EventType.TASK_SKIPPED.value in event_types


class TestToolTracing:
    """Test tool execution tracing."""

    def test_tool_execution_traced(self):
        """Should trace tool execution."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        logger.log_tool_started("summarize", task_id=str(uuid.uuid4()))
        time.sleep(0.01)
        logger.log_tool_completed("summarize", duration_ms=10.0, task_id=str(uuid.uuid4()))

        event_types = [e.event_type for e in events_captured]
        assert EventType.TOOL_STARTED.value in event_types
        assert EventType.TOOL_COMPLETED.value in event_types

    def test_tool_failure_traced(self):
        """Should trace tool failures."""
        from app.tracing import set_event_logger
        
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        events_captured = []

        def on_event(event):
            events_captured.append(event)

        logger = EventLogger(on_event=on_event)
        set_event_logger(logger)

        logger.log_tool_started("fetch_url")
        logger.log_tool_failed("fetch_url", duration_ms=1000.0, error_message="Connection timeout")

        event_types = [e.event_type for e in events_captured]
        assert EventType.TOOL_FAILED.value in event_types


class TestDatabasePersistence:
    """Test that events are persisted to database."""

    def test_events_persisted_to_database(self, tmp_path: Path):
        """Should persist events to execution_events table."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)

        events_created = []

        def on_event(event):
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
                    db_path=db_path,
                )
                events_created.append(event)
            except Exception as e:
                pytest.fail(f"Failed to persist event: {e}")

        logger = EventLogger(on_event=on_event)
        from app.tracing import set_event_logger
        set_event_logger(logger)
        
        logger.log_node_started("test_node", metadata={"data": "test"})

        # Verify event was persisted
        assert len(events_created) > 0, "No events were created"
        
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM execution_events WHERE trace_id = ?", (trace_id,))
            result = cursor.fetchone()
            assert result["cnt"] >= 1, f"Expected at least 1 event, got {result['cnt']}"
        finally:
            conn.close()


class TestContextPropagation:
    """Test trace context propagation through async operations."""

    @pytest.mark.asyncio
    async def test_context_propagates_in_async_function(self):
        """Trace context should propagate to async functions."""
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="async-test")
        set_trace_context(ctx)

        async def async_task():
            current_ctx = get_trace_context()
            assert current_ctx is not None
            assert current_ctx.trace_id == trace_id
            return "done"

        result = await async_task()
        assert result == "done"

    @pytest.mark.asyncio
    async def test_context_in_gather(self):
        """Trace context should propagate through asyncio.gather."""
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="gather-test")
        set_trace_context(ctx)

        async def task1():
            await asyncio.sleep(0.001)
            return get_trace_context().trace_id

        async def task2():
            await asyncio.sleep(0.001)
            return get_trace_context().trace_id

        results = await asyncio.gather(task1(), task2())
        assert all(r == trace_id for r in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
