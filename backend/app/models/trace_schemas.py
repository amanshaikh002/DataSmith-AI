"""
Pydantic models for trace retrieval API responses.
Ensures type safety and schema consistency for Flight Recorder data.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExecutionEventData(BaseModel):
    """Single execution event within a trace."""
    
    event_id: str = Field(..., description="Unique event identifier within trace")
    event_type: str = Field(..., description="Event type (NODE_STARTED, NODE_COMPLETED, etc.)")
    component_name: str = Field(..., description="Component that generated the event (node name, tool name, provider)")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    duration_ms: Optional[float] = Field(None, description="Duration in milliseconds (if completed/failed)")
    status: Optional[str] = Field(None, description="Execution status (success, failed, etc.)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Safe execution metadata")
    error_message: Optional[str] = Field(None, description="Error message (if status is failed)")


class TraceEventsSummary(BaseModel):
    """Summary of event types in a trace."""
    
    total_events: int = Field(..., description="Total number of events")
    by_type: Dict[str, int] = Field(default_factory=dict, description="Count of events by type")


class TraceSummary(BaseModel):
    """Summary of a single trace for list view."""
    
    trace_id: str = Field(..., description="Unique trace identifier")
    conversation_id: Optional[str] = Field(None, description="Conversation ID (groups related traces)")
    query_summary: Optional[str] = Field(None, description="Anonymized query summary")
    execution_status: str = Field(..., description="Execution status (success, partial, failed, cancelled)")
    start_time: str = Field(..., description="ISO 8601 start timestamp")
    end_time: Optional[str] = Field(None, description="ISO 8601 end timestamp")
    total_duration_ms: Optional[float] = Field(None, description="Total execution time in milliseconds")
    model_used: Optional[str] = Field(None, description="LLM model name used")
    total_tokens: Optional[int] = Field(None, description="Total tokens (input + output)")
    event_summary: TraceEventsSummary = Field(..., description="Summary of events in trace")


class TraceDetails(BaseModel):
    """Full details of a single trace."""
    
    trace_id: str = Field(..., description="Unique trace identifier")
    installation_id: str = Field(..., description="Installation that created this trace")
    conversation_id: Optional[str] = Field(None, description="Conversation ID")
    execution_status: str = Field(..., description="Execution status")
    start_time: str = Field(..., description="Start timestamp (ISO 8601)")
    end_time: Optional[str] = Field(None, description="End timestamp (ISO 8601)")
    total_duration_ms: Optional[float] = Field(None, description="Total duration in ms")
    model_used: Optional[str] = Field(None, description="LLM model name")
    input_tokens: Optional[int] = Field(None, description="Input tokens")
    output_tokens: Optional[int] = Field(None, description="Output tokens")
    total_tokens: Optional[int] = Field(None, description="Total tokens")
    total_steps: Optional[int] = Field(None, description="Number of execution steps")
    node_count: Optional[int] = Field(None, description="Number of nodes executed")
    llm_call_count: Optional[int] = Field(None, description="Number of LLM calls")
    tool_call_count: Optional[int] = Field(None, description="Number of tool calls")
    event_summary: TraceEventsSummary = Field(..., description="Summary of events")


class PaginationMetadata(BaseModel):
    """Pagination information for list responses."""
    
    total: int = Field(..., description="Total number of items")
    limit: int = Field(..., description="Items per page")
    offset: int = Field(..., description="Current offset")
    returned: int = Field(..., description="Number of items returned in this response")


class TraceListResponse(BaseModel):
    """Response for GET /api/traces (trace history list)."""
    
    status: str = Field(default="ok", description="Response status")
    data: List[TraceSummary] = Field(..., description="List of traces")
    pagination: PaginationMetadata = Field(..., description="Pagination info")
    error: Optional[str] = Field(None, description="Error message (if status != ok)")


class TraceDetailsResponse(BaseModel):
    """Response for GET /api/traces/{trace_id} (trace details)."""
    
    status: str = Field(default="ok", description="Response status")
    data: Optional[TraceDetails] = Field(None, description="Trace details")
    error: Optional[str] = Field(None, description="Error message (if status != ok)")


class TraceEventsResponse(BaseModel):
    """Response for GET /api/traces/{trace_id}/events (trace events)."""
    
    status: str = Field(default="ok", description="Response status")
    data: List[ExecutionEventData] = Field(..., description="List of events")
    pagination: PaginationMetadata = Field(..., description="Pagination info")
    error: Optional[str] = Field(None, description="Error message (if status != ok)")
