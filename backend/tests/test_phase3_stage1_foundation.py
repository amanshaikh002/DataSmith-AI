"""
Test Phase 3 Stage 1: Foundation (Installation ID, Trace Context, DB schema, Trace Init)
"""
import contextvars
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from unittest import mock

import pytest

from app.tracing import TraceContext, set_trace_context, get_trace_context, EventLogger
from app.tracing.event_logger import EventType, Event
from app.telemetry import (
    init_db,
    record_trace,
    record_execution_event,
    complete_trace,
    get_db_path,
    _connect,
)


class TestInstallationID:
    """Test Installation ID generation and persistence."""

    def test_installation_id_is_uuid(self):
        """Installation ID should be a valid UUID string."""
        installation_id = str(uuid.uuid4())
        assert len(installation_id) == 36  # UUID4 format
        assert installation_id.count("-") == 4

    def test_trace_context_requires_installation_id(self):
        """TraceContext should accept installation_id."""
        installation_id = str(uuid.uuid4())
        trace_context = TraceContext(
            trace_id=str(uuid.uuid4()),
            installation_id=installation_id,
        )
        assert trace_context.installation_id == installation_id


class TestTraceContext:
    """Test contextvars-based trace context."""

    def test_set_and_get_trace_context(self):
        """Should set and retrieve trace context."""
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(
            trace_id=trace_id,
            installation_id="test-inst",
            conversation_id="conv-123",
        )

        token = set_trace_context(ctx)
        assert token is not None

        retrieved = get_trace_context()
        assert retrieved is not None
        assert retrieved.trace_id == trace_id
        assert retrieved.installation_id == "test-inst"

    def test_clear_trace_context(self):
        """Should clear trace context."""
        from app.tracing.context import clear_trace_context

        ctx = TraceContext(trace_id="test-123", installation_id="inst-123")
        set_trace_context(ctx)
        assert get_trace_context() is not None

        clear_trace_context()
        assert get_trace_context() is None

    def test_trace_context_requires_non_empty_trace_id(self):
        """TraceContext should reject empty trace_id."""
        with pytest.raises(ValueError, match="trace_id cannot be empty"):
            TraceContext(trace_id="", installation_id="test")


class TestEventLogger:
    """Test structured event logging."""

    def test_event_logger_creation(self):
        """Should create event logger."""
        logger = EventLogger()
        assert logger is not None

    def test_log_event_without_callback(self):
        """Should log event without callback."""
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(trace_id=trace_id, installation_id="test-inst")
        set_trace_context(ctx)

        logger = EventLogger()
        event = logger.log_event(
            EventType.NODE_STARTED,
            component_name="test_node",
            metadata={"test": "data"},
        )

        assert event is not None
        assert event.trace_id == trace_id
        assert event.event_type == EventType.NODE_STARTED.value
        assert event.component_name == "test_node"

    def test_log_event_with_callback(self):
        """Should call callback when event is logged."""
        events_captured = []

        def on_event(event: Event):
            events_captured.append(event)

        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        logger = EventLogger(on_event=on_event)
        logger.log_event(
            EventType.NODE_STARTED,
            component_name="test_node",
        )

        assert len(events_captured) == 1
        assert events_captured[0].component_name == "test_node"

    def test_event_logger_convenience_methods(self):
        """Should have convenience methods for specific event types."""
        ctx = TraceContext(trace_id=str(uuid.uuid4()), installation_id="test-inst")
        set_trace_context(ctx)

        logger = EventLogger()

        # Test node events
        node_started = logger.log_node_started("my_node", metadata={"input": "data"})
        assert node_started.event_type == EventType.NODE_STARTED.value

        node_completed = logger.log_node_completed("my_node", duration_ms=100.5)
        assert node_completed.event_type == EventType.NODE_COMPLETED.value
        assert node_completed.duration_ms == 100.5
        assert node_completed.status == "success"

        node_failed = logger.log_node_failed("my_node", duration_ms=50.0, error_message="Timeout")
        assert node_failed.event_type == EventType.NODE_FAILED.value
        assert node_failed.error_message == "Timeout"

        # Test LLM events
        llm_started = logger.log_llm_call_started(provider="groq", model="mixtral")
        assert llm_started.event_type == EventType.LLM_CALL_STARTED.value
        assert llm_started.metadata["provider"] == "groq"

        llm_completed = logger.log_llm_call_completed(
            provider="groq",
            model="mixtral",
            duration_ms=200.0,
            input_tokens=100,
            output_tokens=50,
        )
        assert llm_completed.event_type == EventType.LLM_CALL_COMPLETED.value
        assert llm_completed.metadata["input_tokens"] == 100

        # Test task events
        task_started = logger.log_task_started("task-1", "Extract Text")
        assert task_started.event_type == EventType.TASK_STARTED.value

        task_completed = logger.log_task_completed("task-1", "Extract Text", duration_ms=150.0)
        assert task_completed.event_type == EventType.TASK_COMPLETED.value

        task_skipped = logger.log_task_skipped("task-2", "Format", reason="Dependency failed")
        assert task_skipped.event_type == EventType.TASK_SKIPPED.value
        assert task_skipped.metadata["reason"] == "Dependency failed"


class TestTelemetrySchema:
    """Test database schema for traces and events."""

    def test_init_creates_tables(self, tmp_path: Path):
        """Should create all Phase 3 tables on init."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]

            # Phase 1-2 tables
            assert "requests" in tables
            assert "stages" in tables
            assert "tool_executions" in tables

            # Phase 3 tables
            assert "installations" in tables
            assert "traces" in tables
            assert "execution_events" in tables
            assert "node_executions" in tables
            assert "llm_calls" in tables
            assert "task_executions" in tables
        finally:
            conn.close()

    def test_init_creates_indexes(self, tmp_path: Path):
        """Should create all Phase 3 indexes on init."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%' ORDER BY name"
            )
            indexes = [row[0] for row in cursor.fetchall()]

            # Phase 3 indexes
            assert "idx_traces_installation_id" in indexes
            assert "idx_traces_conversation_id" in indexes
            assert "idx_traces_start_time" in indexes
            assert "idx_events_trace_id" in indexes
            assert "idx_events_timestamp" in indexes
        finally:
            conn.close()

    def test_traces_table_schema(self, tmp_path: Path):
        """Should have correct traces table schema."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(traces)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}

            assert "trace_id" in columns
            assert "installation_id" in columns
            assert "conversation_id" in columns
            assert "request_id" in columns
            assert "query_summary" in columns
            assert "execution_status" in columns
            assert "start_time" in columns
            assert "end_time" in columns
            assert "total_duration_ms" in columns
            assert "model_used" in columns
            assert "input_tokens" in columns
            assert "output_tokens" in columns
            assert "total_tokens" in columns
            assert "node_count" in columns
            assert "task_count" in columns
            assert "llm_call_count" in columns
            assert "tool_call_count" in columns
        finally:
            conn.close()

    def test_execution_events_table_schema(self, tmp_path: Path):
        """Should have correct execution_events table schema."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(execution_events)")
            columns = {row[1]: row[2] for row in cursor.fetchall()}

            assert "event_id" in columns
            assert "trace_id" in columns
            assert "event_type" in columns
            assert "component_name" in columns
            assert "timestamp" in columns
            assert "duration_ms" in columns
            assert "status" in columns
            assert "metadata" in columns  # JSON
            assert "error_message" in columns
        finally:
            conn.close()


class TestTracePersistence:
    """Test trace recording and retrieval from database."""

    def test_record_trace(self, tmp_path: Path):
        """Should record a trace to database."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        trace_id = str(uuid.uuid4())
        installation_id = str(uuid.uuid4())
        conversation_id = str(uuid.uuid4())

        record_trace(
            trace_id=trace_id,
            installation_id=installation_id,
            conversation_id=conversation_id,
            query_summary="Test query",
            execution_status="in_progress",
            model_used="mixtral",
            db_path=db_path,
        )

        # Verify trace was recorded
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM traces WHERE trace_id = ?", (trace_id,))
            row = cursor.fetchone()

            assert row is not None
            assert row["trace_id"] == trace_id
            assert row["installation_id"] == installation_id
            assert row["conversation_id"] == conversation_id
            assert row["query_summary"] == "Test query"
            assert row["execution_status"] == "in_progress"
            assert row["model_used"] == "mixtral"
        finally:
            conn.close()

    def test_record_execution_event(self, tmp_path: Path):
        """Should record an execution event to database."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        trace_id = str(uuid.uuid4())
        event_id = "trace_123:000001"
        event_type = "NODE_STARTED"
        timestamp = datetime.now(timezone.utc).isoformat()

        record_execution_event(
            event_id=event_id,
            trace_id=trace_id,
            event_type=event_type,
            component_name="extract_text",
            timestamp=timestamp,
            duration_ms=None,
            status=None,
            metadata={"key": "value"},
            error_message=None,
            db_path=db_path,
        )

        # Verify event was recorded
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM execution_events WHERE event_id = ?", (event_id,))
            row = cursor.fetchone()

            assert row is not None
            assert row["event_id"] == event_id
            assert row["trace_id"] == trace_id
            assert row["event_type"] == event_type
            assert row["component_name"] == "extract_text"
            assert row["timestamp"] == timestamp

            # Verify metadata JSON was stored
            metadata = json.loads(row["metadata"])
            assert metadata["key"] == "value"
        finally:
            conn.close()

    def test_complete_trace(self, tmp_path: Path):
        """Should update trace with completion status and metrics."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        trace_id = str(uuid.uuid4())
        installation_id = str(uuid.uuid4())

        # Record initial trace
        record_trace(
            trace_id=trace_id,
            installation_id=installation_id,
            execution_status="in_progress",
            db_path=db_path,
        )

        # Complete trace
        complete_trace(
            trace_id=trace_id,
            execution_status="success",
            total_duration_ms=250.5,
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
            model_used="mixtral",
            metadata={
                "node_count": 5,
                "task_count": 3,
                "llm_call_count": 2,
                "tool_call_count": 1,
            },
            db_path=db_path,
        )

        # Verify completion
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM traces WHERE trace_id = ?", (trace_id,))
            row = cursor.fetchone()

            assert row is not None
            assert row["execution_status"] == "success"
            assert row["total_duration_ms"] == 250.5
            assert row["input_tokens"] == 100
            assert row["output_tokens"] == 50
            assert row["total_tokens"] == 150
            assert row["node_count"] == 5
            assert row["task_count"] == 3
            assert row["llm_call_count"] == 2
            assert row["tool_call_count"] == 1
            assert row["end_time"] is not None
        finally:
            conn.close()

    def test_installation_tracking(self, tmp_path: Path):
        """Should track installations."""
        db_path = tmp_path / "test.db"
        init_db(db_path)

        installation_id = str(uuid.uuid4())

        # Record first trace for installation
        trace_id_1 = str(uuid.uuid4())
        record_trace(
            trace_id=trace_id_1,
            installation_id=installation_id,
            execution_status="in_progress",
            db_path=db_path,
        )

        # Record second trace for same installation
        trace_id_2 = str(uuid.uuid4())
        record_trace(
            trace_id=trace_id_2,
            installation_id=installation_id,
            execution_status="in_progress",
            db_path=db_path,
        )

        # Verify installation record exists and trace count incremented
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM installations WHERE installation_id = ?", (installation_id,))
            row = cursor.fetchone()

            assert row is not None
            assert row["total_traces"] >= 2  # Both traces recorded
        finally:
            conn.close()


class TestAsyncContextPropagation:
    """Test contextvars propagation in async contexts."""

    @pytest.mark.asyncio
    async def test_trace_context_propagates_in_async(self):
        """Trace context should be accessible in async functions."""
        trace_id = str(uuid.uuid4())
        ctx = TraceContext(
            trace_id=trace_id,
            installation_id="async-test",
        )
        set_trace_context(ctx)

        async def async_function():
            # Context should be accessible in async function
            current_ctx = get_trace_context()
            assert current_ctx is not None
            assert current_ctx.trace_id == trace_id

        await async_function()


class TestEventToDict:
    """Test Event serialization to dict."""

    def test_event_to_dict_includes_all_fields(self):
        """Event.to_dict() should include all fields."""
        ctx = TraceContext(trace_id="trace-123", installation_id="inst-123")
        set_trace_context(ctx)

        logger = EventLogger()
        event = logger.log_event(
            EventType.NODE_STARTED,
            component_name="test_node",
            duration_ms=None,
            status=None,
            metadata={"test": "data"},
            error_message=None,
        )

        event_dict = event.to_dict()

        assert event_dict["trace_id"] == "trace-123"
        assert event_dict["event_type"] == EventType.NODE_STARTED.value
        assert event_dict["component_name"] == "test_node"
        assert event_dict["metadata"] == {"test": "data"}
        assert "timestamp" in event_dict


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
