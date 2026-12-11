"""
Instrumentation helpers for tracing execution components.
Provides decorators and utilities to add tracing to nodes, tasks, and tools.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Dict, Optional, TypeVar, cast

from .context import get_trace_context
from .event_logger import EventLogger, EventType, get_event_logger

log = logging.getLogger(__name__)

T = TypeVar("T")


def safe_summarize_obj(obj: Any, max_len: int = 200) -> str:
    """
    Create a safe summary of an object for logging.
    Avoids exposing private document contents, API keys, credentials.
    """
    if obj is None:
        return "(None)"
    
    if isinstance(obj, str):
        # Truncate long strings
        if len(obj) > max_len:
            return f"{obj[:max_len]}... ({len(obj)} chars)"
        return obj
    
    if isinstance(obj, (int, float, bool)):
        return str(obj)
    
    if isinstance(obj, dict):
        # Sanitize dict keys that might contain secrets
        secret_keys = {"password", "token", "api_key", "secret", "credential", "key"}
        safe_dict = {
            k: f"<{type(v).__name__}>" 
            for k, v in list(obj.items())[:5]  # First 5 items
            if k.lower() not in secret_keys
        }
        return str(safe_dict)
    
    if isinstance(obj, (list, tuple)):
        return f"{type(obj).__name__}[{len(obj)}]"
    
    return f"{type(obj).__name__}"


def trace_node(node_name: str) -> Callable[[Callable], Callable]:
    """
    Decorator to trace a LangGraph node.
    
    Usage:
        @trace_node("my_node")
        def my_node(state: AgentState) -> AgentState:
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(state: Any) -> Any:
            trace_ctx = get_trace_context()
            if not trace_ctx:
                # No trace context - just run normally
                return func(state)
            
            logger = get_event_logger()
            if not logger:
                # No event logger - just run normally
                return func(state)
            
            t_start = time.time()
            ts_start = datetime.now(timezone.utc).isoformat()
            
            # Log NODE_STARTED
            logger.log_node_started(node_name, metadata={"start_time": ts_start})
            
            try:
                # Execute node
                result = func(state)
                
                # Log NODE_COMPLETED
                duration_ms = round((time.time() - t_start) * 1000, 2)
                input_summary = safe_summarize_obj(state)
                output_summary = safe_summarize_obj(result)
                
                logger.log_node_completed(
                    node_name,
                    duration_ms=duration_ms,
                    metadata={
                        "input_summary": input_summary,
                        "output_summary": output_summary,
                    },
                )
                
                return result
            
            except Exception as e:
                # Log NODE_FAILED
                duration_ms = round((time.time() - t_start) * 1000, 2)
                logger.log_node_failed(
                    node_name,
                    duration_ms=duration_ms,
                    error_message=str(e),
                )
                # Re-raise to preserve original error handling
                raise
        
        return wrapper
    
    return decorator


def trace_task_execution(
    task_id: str,
    task_name: str,
    logger: Optional[EventLogger] = None,
) -> tuple[Callable[[Callable], Callable], Dict[str, Any]]:
    """
    Context manager wrapper for tracing task execution.
    Returns decorator and metadata dict for task tracking.
    """
    class TaskTracer:
        def __init__(self):
            self.task_id = task_id
            self.task_name = task_name
            self.logger = logger or get_event_logger()
            self.t_start = None
            self.ts_start = None
            self.metadata = {}
        
        def __enter__(self):
            if self.logger:
                self.t_start = time.time()
                self.ts_start = datetime.now(timezone.utc).isoformat()
                self.logger.log_task_started(
                    self.task_id,
                    self.task_name,
                    metadata={"start_time": self.ts_start},
                )
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if not self.logger:
                return
            
            duration_ms = round((time.time() - self.t_start) * 1000, 2)
            
            if exc_type is not None:
                # Task failed
                self.logger.log_task_failed(
                    self.task_id,
                    self.task_name,
                    duration_ms=duration_ms,
                    error_message=str(exc_val),
                )
                return False  # Re-raise exception
            else:
                # Task completed
                self.logger.log_task_completed(
                    self.task_id,
                    self.task_name,
                    duration_ms=duration_ms,
                )
                return True
    
    return TaskTracer()


class ExecutionTimer:
    """Context manager for timing execution blocks."""
    
    def __init__(self, name: str = "operation"):
        self.name = name
        self.t_start = None
        self.duration_ms = None
        self.ts_start = None
    
    def __enter__(self):
        self.t_start = time.time()
        self.ts_start = datetime.now(timezone.utc).isoformat()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.duration_ms = round((time.time() - self.t_start) * 1000, 2)
        return False  # Don't suppress exceptions


def get_or_create_event_logger_singleton(
    on_event_callback: Optional[Callable[[Any], None]] = None,
) -> EventLogger:
    """
    Get the global event logger, or create one if it doesn't exist.
    If a callback is provided, set it as the event handler.
    """
    logger = get_event_logger()
    
    if logger is None:
        logger = EventLogger(on_event=on_event_callback)
        from . import set_event_logger
        set_event_logger(logger)
    
    return logger
