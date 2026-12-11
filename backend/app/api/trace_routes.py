"""
Trace Retrieval API - Flight Recorder endpoints for examining execution history.
Provides endpoints to retrieve traces, trace details, and execution events.
"""
import json
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query

from ..models.trace_schemas import (
    TraceListResponse,
    TraceDetailsResponse,
    TraceEventsResponse,
    TraceSummary,
    TraceDetails,
    ExecutionEventData,
    TraceEventsSummary,
    PaginationMetadata,
)
from ..telemetry import _connect, init_db

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/traces", tags=["traces"])

# Constants
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
DEFAULT_OFFSET = 0


def _sanitize_metadata(metadata_str: Optional[str]) -> dict:
    """
    Parse and sanitize metadata JSON.
    Filters out sensitive keys and truncates long strings.
    """
    if not metadata_str:
        return {}
    
    try:
        metadata = json.loads(metadata_str)
        if not isinstance(metadata, dict):
            return {}
        
        # Whitelist safe keys to avoid leaking sensitive data
        safe_keys = {
            'duration_ms', 'status', 'file_count', 'files_extracted',
            'chunks_retrieved', 'tools_executed', 'plan', 'intent',
            'confidence', 'ambiguity_type', 'modality', 'modalities',
            'token_count', 'task_count', 'completed_tasks', 'failed_tasks',
            'skipped_tasks', 'preview', 'task_id', 'reason'
        }
        
        sanitized = {}
        for key, value in metadata.items():
            if key.lower() in safe_keys:
                # Truncate long string values
                if isinstance(value, str) and len(value) > 500:
                    sanitized[key] = value[:500] + "..."
                else:
                    sanitized[key] = value
        
        return sanitized
    except (json.JSONDecodeError, TypeError):
        return {}


@router.get("", response_model=TraceListResponse)
async def list_traces(
    installation_id: str = Query(..., description="Installation ID"),
    conversation_id: Optional[str] = Query(None, description="Filter by conversation (optional)"),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description="Items per page"),
    offset: int = Query(DEFAULT_OFFSET, ge=0, description="Pagination offset"),
):
    """
    Retrieve trace history for an installation.
    
    Traces are returned newest first. Optionally filter by conversation.
    Each trace includes a summary of events contained within.
    """
    try:
        init_db()
        conn = _connect()
        
        try:
            # Build WHERE clause
            where_clause = "WHERE t.installation_id = ?"
            params = [installation_id]
            
            if conversation_id:
                where_clause += " AND t.conversation_id = ?"
                params.append(conversation_id)
            
            # Get total count
            count_query = f"SELECT COUNT(*) as cnt FROM traces t {where_clause}"
            count_row = conn.execute(count_query, params).fetchone()
            total = count_row["cnt"] if count_row else 0
            
            # Get traces with event counts
            traces_query = f"""
                SELECT 
                    t.trace_id,
                    t.conversation_id,
                    t.query_summary,
                    t.execution_status,
                    t.start_time,
                    t.end_time,
                    t.total_duration_ms,
                    t.model_used,
                    t.total_tokens,
                    COUNT(DISTINCT e.event_id) as event_count,
                    GROUP_CONCAT(DISTINCT e.event_type) as event_types
                FROM traces t
                LEFT JOIN execution_events e ON t.trace_id = e.trace_id
                {where_clause}
                GROUP BY t.trace_id
                ORDER BY t.start_time DESC
                LIMIT ? OFFSET ?
            """
            
            trace_rows = conn.execute(traces_query, params + [limit, offset]).fetchall()
            
            # Build response data
            traces = []
            for row in trace_rows:
                # Count events by type
                event_types_str = row["event_types"] or ""
                event_types = {}
                if event_types_str:
                    for et in event_types_str.split(","):
                        event_types[et] = event_types.get(et, 0) + 1
                
                # Count events by type (more accurate)
                detailed_counts = conn.execute(
                    "SELECT event_type, COUNT(*) as cnt FROM execution_events WHERE trace_id = ? GROUP BY event_type",
                    (row["trace_id"],)
                ).fetchall()
                event_types = {r["event_type"]: r["cnt"] for r in detailed_counts}
                
                traces.append(TraceSummary(
                    trace_id=row["trace_id"],
                    conversation_id=row["conversation_id"],
                    query_summary=row["query_summary"],
                    execution_status=row["execution_status"],
                    start_time=row["start_time"],
                    end_time=row["end_time"],
                    total_duration_ms=row["total_duration_ms"],
                    model_used=row["model_used"],
                    total_tokens=row["total_tokens"],
                    event_summary=TraceEventsSummary(
                        total_events=row["event_count"] or 0,
                        by_type=event_types,
                    ),
                ))
            
            return TraceListResponse(
                status="ok",
                data=traces,
                pagination=PaginationMetadata(
                    total=total,
                    limit=limit,
                    offset=offset,
                    returned=len(traces),
                ),
            )
        
        finally:
            conn.close()
    
    except Exception as e:
        log.error(f"Error listing traces: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve traces")


@router.get("/{trace_id}", response_model=TraceDetailsResponse)
async def get_trace_details(
    trace_id: str = Path(..., description="Trace ID"),
    installation_id: str = Query(..., description="Installation ID (for ownership verification)"),
):
    """
    Retrieve full details for a single trace.
    
    Returns comprehensive metadata including execution status, timing, tokens, and event summary.
    Installation ID is required to verify ownership and prevent data leakage.
    """
    try:
        init_db()
        conn = _connect()
        
        try:
            # Get trace with ownership verification
            trace_row = conn.execute(
                """
                SELECT * FROM traces
                WHERE trace_id = ? AND installation_id = ?
                """,
                (trace_id, installation_id),
            ).fetchone()
            
            if not trace_row:
                # Return 404 without exposing whether trace exists (ownership leak prevention)
                raise HTTPException(status_code=404, detail="Trace not found")
            
            # Get event type counts
            event_counts = conn.execute(
                "SELECT event_type, COUNT(*) as cnt FROM execution_events WHERE trace_id = ? GROUP BY event_type",
                (trace_id,)
            ).fetchall()
            event_types = {r["event_type"]: r["cnt"] for r in event_counts}
            
            total_events = sum(event_types.values())
            
            details = TraceDetails(
                trace_id=trace_row["trace_id"],
                installation_id=trace_row["installation_id"],
                conversation_id=trace_row["conversation_id"],
                execution_status=trace_row["execution_status"],
                start_time=trace_row["start_time"],
                end_time=trace_row["end_time"],
                total_duration_ms=trace_row["total_duration_ms"],
                model_used=trace_row["model_used"],
                input_tokens=trace_row["input_tokens"],
                output_tokens=trace_row["output_tokens"],
                total_tokens=trace_row["total_tokens"],
                total_steps=trace_row["total_steps"],
                node_count=trace_row["node_count"],
                llm_call_count=trace_row["llm_call_count"],
                tool_call_count=trace_row["tool_call_count"],
                event_summary=TraceEventsSummary(
                    total_events=total_events,
                    by_type=event_types,
                ),
            )
            
            return TraceDetailsResponse(
                status="ok",
                data=details,
            )
        
        finally:
            conn.close()
    
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error retrieving trace details: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve trace details")


@router.get("/{trace_id}/events", response_model=TraceEventsResponse)
async def get_trace_events(
    trace_id: str = Path(..., description="Trace ID"),
    installation_id: str = Query(..., description="Installation ID (for ownership verification)"),
    limit: int = Query(100, ge=1, le=1000, description="Items per page"),
    offset: int = Query(DEFAULT_OFFSET, ge=0, description="Pagination offset"),
    event_type: Optional[str] = Query(None, description="Filter by event type (optional)"),
):
    """
    Retrieve execution events for a trace in chronological order.
    
    Events are ordered by timestamp and event_id for stable sorting.
    Installation ID is required for ownership verification.
    """
    try:
        init_db()
        conn = _connect()
        
        try:
            # Verify trace exists and belongs to installation (via FK to traces table)
            trace_row = conn.execute(
                "SELECT trace_id FROM traces WHERE trace_id = ? AND installation_id = ?",
                (trace_id, installation_id),
            ).fetchone()
            
            if not trace_row:
                raise HTTPException(status_code=404, detail="Trace not found")
            
            # Build WHERE clause
            where_clause = "WHERE trace_id = ?"
            params = [trace_id]
            
            if event_type:
                where_clause += " AND event_type = ?"
                params.append(event_type)
            
            # Get total count
            count_query = f"SELECT COUNT(*) as cnt FROM execution_events {where_clause}"
            count_row = conn.execute(count_query, params).fetchone()
            total = count_row["cnt"] if count_row else 0
            
            # Get events with stable ordering
            events_query = f"""
                SELECT 
                    event_id,
                    event_type,
                    component_name,
                    timestamp,
                    duration_ms,
                    status,
                    metadata,
                    error_message
                FROM execution_events
                {where_clause}
                ORDER BY timestamp ASC, event_id ASC
                LIMIT ? OFFSET ?
            """
            
            event_rows = conn.execute(events_query, params + [limit, offset]).fetchall()
            
            # Build response data
            events = []
            for row in event_rows:
                events.append(ExecutionEventData(
                    event_id=row["event_id"],
                    event_type=row["event_type"],
                    component_name=row["component_name"],
                    timestamp=row["timestamp"],
                    duration_ms=row["duration_ms"],
                    status=row["status"],
                    metadata=_sanitize_metadata(row["metadata"]),
                    error_message=row["error_message"],
                ))
            
            return TraceEventsResponse(
                status="ok",
                data=events,
                pagination=PaginationMetadata(
                    total=total,
                    limit=limit,
                    offset=offset,
                    returned=len(events),
                ),
            )
        
        finally:
            conn.close()
    
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error retrieving trace events: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve trace events")
