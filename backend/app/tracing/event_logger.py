"""
Structured event logging for execution traces.
Events are logged to SQLite and SSE streamed to the client.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, Optional

from .context import get_trace_context

log = logging.getLogger(__name__)


class EventType(str, Enum):
    """Enumeration of trace event types."""
    
    REQUEST_RECEIVED = "REQUEST_RECEIVED"
    TRACE_STARTED = "TRACE_STARTED"
    
    NODE_STARTED = "NODE_STARTED"
    NODE_COMPLETED = "NODE_COMPLETED"
    NODE_FAILED = "NODE_FAILED"
    
    LLM_CALL_STARTED = "LLM_CALL_STARTED"
    LLM_CALL_COMPLETED = "LLM_CALL_COMPLETED"
    LLM_CALL_FAILED = "LLM_CALL_FAILED"
    
    TOOL_STARTED = "TOOL_STARTED"
    TOOL_COMPLETED = "TOOL_COMPLETED"
    TOOL_FAILED = "TOOL_FAILED"
    
    TASK_STARTED = "TASK_STARTED"
    TASK_COMPLETED = "TASK_COMPLETED"
    TASK_FAILED = "TASK_FAILED"
    TASK_SKIPPED = "TASK_SKIPPED"
    
    EXECUTION_COMPLETED = "EXECUTION_COMPLETED"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    EXECUTION_CANCELLED = "EXECUTION_CANCELLED"


class ExecutionStatus(str, Enum):
    """Enumeration of execution statuses."""
    
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Event:
    """Represents a single trace event."""
    
    __slots__ = (
        "event_id",
        "trace_id",
        "event_type",
        "component_name",
        "timestamp",
        "duration_ms",
        "status",
        "metadata",
        "error_message",
    )
    
    def __init__(
        self,
        event_id: str,
        trace_id: str,
        event_type: EventType | str,
        component_name: str,
        timestamp: str,
        duration_ms: Optional[float] = None,
        status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ):
        self.event_id = event_id
        self.trace_id = trace_id
        self.event_type = event_type if isinstance(event_type, str) else event_type.value
        self.component_name = component_name
        self.timestamp = timestamp
        self.duration_ms = duration_ms
        self.status = status
        self.metadata = metadata or {}
        self.error_message = error_message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for JSON serialization."""
        return {
            "event_id": self.event_id,
            "trace_id": self.trace_id,
            "event_type": self.event_type,
            "component_name": self.component_name,
            "timestamp": self.timestamp,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "metadata": self.metadata,
            "error_message": self.error_message,
        }


class EventLogger:
    """
    Logs structured events to a callback (typically for persistence and SSE streaming).
    Thread-safe for concurrent event logging.
    """
    
    def __init__(self, on_event: Optional[Callable[[Event], None]] = None):
        """
        Initialize the event logger.
        
        Args:
            on_event: Callback function called for each logged event.
                      Useful for persistence and SSE streaming.
        """
        self.on_event = on_event
        self._lock = threading.Lock()
        self._event_counter = 0
    
    def _generate_event_id(self) -> str:
        """Generate a unique event ID within this trace."""
        with self._lock:
            self._event_counter += 1
            trace_ctx = get_trace_context()
            trace_id = trace_ctx.trace_id if trace_ctx else "unknown"
            return f"{trace_id}:{self._event_counter:06d}"
    
    def log_event(
        self,
        event_type: EventType | str,
        component_name: str,
        duration_ms: Optional[float] = None,
        status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
    ) -> Event:
        """
        Log a structured event.
        
        Args:
            event_type: Type of event (from EventType enum or string).
            component_name: Name of component generating the event.
            duration_ms: Duration in milliseconds (for completed/failed events).
            status: Status of the operation (e.g., 'success', 'failed').
            metadata: Additional metadata for the event.
            error_message: Error message if the event represents a failure.
        
        Returns:
            The logged Event object.
        """
        trace_ctx = get_trace_context()
        if not trace_ctx:
            log.warning(f"log_event called without trace context: {event_type}")
            return None
        
        event = Event(
            event_id=self._generate_event_id(),
            trace_id=trace_ctx.trace_id,
            event_type=event_type,
            component_name=component_name,
            timestamp=datetime.now(timezone.utc).isoformat(),
            duration_ms=duration_ms,
            status=status,
            metadata=metadata,
            error_message=error_message,
        )
        
        if self.on_event:
            try:
                self.on_event(event)
            except Exception as e:
                log.error(f"Error in on_event callback: {e}")
        
        return event
    
    def log_node_started(
        self,
        node_name: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a node starting."""
        return self.log_event(
            EventType.NODE_STARTED,
            component_name=node_name,
            metadata=metadata or {},
        )
    
    def log_node_completed(
        self,
        node_name: str,
        duration_ms: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a node completing successfully."""
        return self.log_event(
            EventType.NODE_COMPLETED,
            component_name=node_name,
            duration_ms=duration_ms,
            status="success",
            metadata=metadata or {},
        )
    
    def log_node_failed(
        self,
        node_name: str,
        duration_ms: float,
        error_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a node failing."""
        return self.log_event(
            EventType.NODE_FAILED,
            component_name=node_name,
            duration_ms=duration_ms,
            status="failed",
            metadata=metadata or {},
            error_message=error_message,
        )
    
    def log_llm_call_started(
        self,
        provider: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log an LLM call starting."""
        return self.log_event(
            EventType.LLM_CALL_STARTED,
            component_name=f"llm_{provider}",
            metadata={**(metadata or {}), "provider": provider, "model": model},
        )
    
    def log_llm_call_completed(
        self,
        provider: str,
        model: str,
        duration_ms: float,
        input_tokens: int,
        output_tokens: int,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log an LLM call completing successfully."""
        return self.log_event(
            EventType.LLM_CALL_COMPLETED,
            component_name=f"llm_{provider}",
            duration_ms=duration_ms,
            status="success",
            metadata={
                **(metadata or {}),
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            },
        )
    
    def log_llm_call_failed(
        self,
        provider: str,
        model: str,
        duration_ms: float,
        error_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log an LLM call failing."""
        return self.log_event(
            EventType.LLM_CALL_FAILED,
            component_name=f"llm_{provider}",
            duration_ms=duration_ms,
            status="failed",
            metadata={**(metadata or {}), "provider": provider, "model": model},
            error_message=error_message,
        )
    
    def log_tool_started(
        self,
        tool_name: str,
        task_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a tool execution starting."""
        return self.log_event(
            EventType.TOOL_STARTED,
            component_name=tool_name,
            metadata={**(metadata or {}), "task_id": task_id},
        )
    
    def log_tool_completed(
        self,
        tool_name: str,
        duration_ms: float,
        task_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a tool execution completing successfully."""
        return self.log_event(
            EventType.TOOL_COMPLETED,
            component_name=tool_name,
            duration_ms=duration_ms,
            status="success",
            metadata={**(metadata or {}), "task_id": task_id},
        )
    
    def log_tool_failed(
        self,
        tool_name: str,
        duration_ms: float,
        error_message: str,
        task_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a tool execution failing."""
        return self.log_event(
            EventType.TOOL_FAILED,
            component_name=tool_name,
            duration_ms=duration_ms,
            status="failed",
            metadata={**(metadata or {}), "task_id": task_id},
            error_message=error_message,
        )
    
    def log_task_started(
        self,
        task_id: str,
        task_name: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a task starting."""
        return self.log_event(
            EventType.TASK_STARTED,
            component_name=task_name,
            metadata={**(metadata or {}), "task_id": task_id},
        )
    
    def log_task_completed(
        self,
        task_id: str,
        task_name: str,
        duration_ms: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a task completing successfully."""
        return self.log_event(
            EventType.TASK_COMPLETED,
            component_name=task_name,
            duration_ms=duration_ms,
            status="success",
            metadata={**(metadata or {}), "task_id": task_id},
        )
    
    def log_task_failed(
        self,
        task_id: str,
        task_name: str,
        duration_ms: float,
        error_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a task failing."""
        return self.log_event(
            EventType.TASK_FAILED,
            component_name=task_name,
            duration_ms=duration_ms,
            status="failed",
            metadata={**(metadata or {}), "task_id": task_id},
            error_message=error_message,
        )
    
    def log_task_skipped(
        self,
        task_id: str,
        task_name: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log a task being skipped."""
        return self.log_event(
            EventType.TASK_SKIPPED,
            component_name=task_name,
            status="skipped",
            metadata={**(metadata or {}), "task_id": task_id, "reason": reason},
        )
    
    def log_execution_completed(
        self,
        total_duration_ms: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log the overall execution completing successfully."""
        return self.log_event(
            EventType.EXECUTION_COMPLETED,
            component_name="execution",
            duration_ms=total_duration_ms,
            status="success",
            metadata=metadata or {},
        )
    
    def log_execution_failed(
        self,
        total_duration_ms: float,
        error_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log the overall execution failing."""
        return self.log_event(
            EventType.EXECUTION_FAILED,
            component_name="execution",
            duration_ms=total_duration_ms,
            status="failed",
            metadata=metadata or {},
            error_message=error_message,
        )
    
    def log_execution_cancelled(
        self,
        total_duration_ms: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Event:
        """Log the overall execution being cancelled."""
        return self.log_event(
            EventType.EXECUTION_CANCELLED,
            component_name="execution",
            duration_ms=total_duration_ms,
            status="cancelled",
            metadata=metadata or {},
        )


# Global event logger instance
_event_logger: Optional[EventLogger] = None


def get_event_logger() -> Optional[EventLogger]:
    """Get the global event logger instance."""
    return _event_logger


def set_event_logger(logger: EventLogger) -> None:
    """Set the global event logger instance."""
    global _event_logger
    _event_logger = logger
