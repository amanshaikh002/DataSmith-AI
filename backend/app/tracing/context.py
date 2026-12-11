"""
Contextvars-based trace context manager for async-safe trace propagation.
"""
from __future__ import annotations

import contextvars
from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4


@dataclass
class TraceContext:
    """Immutable trace context for a single request execution."""
    
    trace_id: str = field(default_factory=lambda: str(uuid4()))
    installation_id: Optional[str] = None
    conversation_id: Optional[str] = None
    request_id: Optional[str] = None
    parent_trace_id: Optional[str] = None
    
    def __post_init__(self):
        """Validate trace context."""
        if not self.trace_id:
            raise ValueError("trace_id cannot be empty")


# Contextvars for async-safe trace context propagation
_trace_context_var: contextvars.ContextVar[Optional[TraceContext]] = contextvars.ContextVar(
    "trace_context",
    default=None
)


def get_trace_context() -> Optional[TraceContext]:
    """Get the current trace context from contextvars."""
    return _trace_context_var.get()


def set_trace_context(ctx: TraceContext) -> contextvars.Token[Optional[TraceContext]]:
    """Set the trace context in contextvars, returning a token for reset if needed."""
    return _trace_context_var.set(ctx)


def clear_trace_context() -> None:
    """Clear the trace context."""
    _trace_context_var.set(None)
