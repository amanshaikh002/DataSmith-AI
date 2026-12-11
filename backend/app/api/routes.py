import json
import time
import uuid
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from ..agent.graph import agent_graph
from ..agent.state import AgentState
from ..config import settings
from ..llm_client import get_request_usage_tracker, start_request_usage_tracker
from ..models.performance_schemas import PerformanceResponse
from ..telemetry import (
    get_performance_metrics,
    record_request,
    record_trace,
    record_execution_event,
    complete_trace,
)
from ..tracing import TraceContext, set_trace_context
from ..tracing.instrumentation import get_or_create_event_logger_singleton

router = APIRouter()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_PDF_TYPES = {"application/pdf"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/mp4", "audio/x-m4a", "audio/ogg", "audio/flac"}
MAX_BYTES = settings.max_file_size_mb * 1024 * 1024


def _classify_file(content_type: str, filename: str) -> str:
    if content_type in ALLOWED_IMAGE_TYPES or filename.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        return "image"
    if content_type in ALLOWED_PDF_TYPES or filename.lower().endswith(".pdf"):
        return "pdf"
    if content_type in ALLOWED_AUDIO_TYPES or filename.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm")):
        return "audio"
    return "text"


@router.get("/health")
async def health():
    from ..config import settings
    return {"status": "ok", "model": settings.active_model, "provider": settings.active_provider}


@router.post("/chat")
async def chat(
    query: str = Form(default=""),
    session_id: Optional[str] = Form(default=None),
    installation_id: Optional[str] = Form(default=None),
    files: List[UploadFile] = File(default=[]),
):
    from datetime import datetime, timezone
    
    run_id = str(uuid.uuid4())
    if not session_id:
        session_id = run_id

    raw_files: dict = {}
    file_types: dict = {}

    for upload in files:
        raw = await upload.read()
        if len(raw) > MAX_BYTES:
            continue  # silently skip oversized files
        fname = upload.filename or f"file_{len(raw_files)}"
        ftype = _classify_file(upload.content_type or "", fname)
        raw_files[fname] = raw
        file_types[fname] = ftype

    initial_state: AgentState = {
        "messages": [],
        "user_query": query,
        "raw_files": raw_files,
        "extracted_texts": {},
        "file_types": file_types,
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
        "request_id": run_id,
        "stage_timings": {},
        "final_response": "",
        "tokens_input": 0,
        "tokens_output": 0,
        "session_id": session_id,
        "events": [],
        # Phase 2 — Task decomposition
        "task_plan": None,
        "should_use_task_decomposition": False,
        "task_execution_results": {},
    }

    # Initialize trace context
    trace_id = str(uuid.uuid4())
    trace_context = TraceContext(
        trace_id=trace_id,
        installation_id=installation_id or "unknown",
        conversation_id=session_id,
        request_id=run_id,
    )
    set_trace_context(trace_context)

    async def event_stream():
        """
        Stream SSE events progressively as each LangGraph node completes.
        Using graph.astream(stream_mode='values') yields the full accumulated state
        after each node, so even if a later node crashes, earlier events (like
        'extracted') are still sent to the client.
        
        ASYNC iteration with astream() — compatible with async task nodes and FastAPI.
        """
        # Initialize trace and event logging with database callback
        t_trace_start = time.time()
        trace_start_iso = datetime.now(timezone.utc).isoformat()
        
        # Create event callback that persists to database
        def on_event_callback(event):
            """Callback to persist trace events to database."""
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
                )
            except Exception as e:
                # Telemetry must never interrupt execution
                import logging
                logging.warning(f"Failed to persist trace event: {e}")
        
        # Initialize event logger with database callback
        event_logger = get_or_create_event_logger_singleton(on_event_callback=on_event_callback)
        
        # Record trace initialization
        query_summary = query[:100] if query else "(no query)"
        record_trace(
            trace_id=trace_id,
            installation_id=trace_context.installation_id,
            conversation_id=session_id,
            request_id=run_id,
            query_summary=query_summary,
            execution_status="in_progress",
            model_used=settings.active_model,
        )
        
        # Emit trace_started event to client
        trace_started_event = {
            "type": "trace_started",
            "trace_id": trace_id,
            "installation_id": trace_context.installation_id,
            "conversation_id": session_id,
            "timestamp": trace_start_iso,
        }
        yield f"data: {json.dumps(trace_started_event)}\n\n"
        
        start_request_usage_tracker()
        t_req_start = time.time()
        emitted_count = 0
        last_state: dict = initial_state
        stream_error_category: Optional[str] = None
        execution_status = "success"
        try:
            # Use astream() for proper async iteration with async task nodes
            async for step in agent_graph.astream(initial_state, stream_mode="values"):
                last_state = step
                all_events = step.get("events", [])
                for event in all_events[emitted_count:]:
                    yield f"data: {json.dumps(event)}\n\n"
                emitted_count = len(all_events)
        except Exception as exc:
            execution_status = "failed"
            stream_error_category = "rate_limit" if "429" in str(exc) else "stream_error"
            error_event = {"type": "error", "message": str(exc), "recoverable": False}
            yield f"data: {json.dumps(error_event)}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        finally:
            try:
                total_ms = round((time.time() - t_req_start) * 1000, 2)
                trace_total_ms = round((time.time() - t_trace_start) * 1000, 2)
                statuses = last_state.get("modality_statuses") or {}
                modalities_used = sorted(set(file_types.values())) if file_types else ["text"]
                if query.strip() and file_types and "text" not in modalities_used:
                    modalities_used = ["text"] + modalities_used

                succeeded_mods = sorted({
                    st.get("file_type", "text")
                    for st in statuses.values()
                    if st.get("status") == "done"
                })
                failed_mods = sorted({
                    st.get("file_type", "text")
                    for st in statuses.values()
                    if st.get("status") == "error"
                })
                if query.strip() and not stream_error_category and "text" not in succeeded_mods:
                    succeeded_mods = ["text"] + succeeded_mods

                if stream_error_category:
                    completion_status = "failed"
                    execution_status = "failed"
                elif failed_mods and succeeded_mods:
                    completion_status = "partial"
                    execution_status = "partial"
                elif failed_mods and not succeeded_mods:
                    completion_status = "failed"
                    execution_status = "failed"
                else:
                    completion_status = "success"
                    execution_status = "success"

                fusion_ctx = last_state.get("fusion_context") or {}
                if last_state.get("needs_clarification"):
                    workflow_type = "clarification"
                elif fusion_ctx.get("performed"):
                    workflow_type = "multimodal_fusion"
                elif file_types:
                    workflow_type = "single_modality"
                else:
                    workflow_type = "text_only"

                tracker = get_request_usage_tracker()
                has_exact = tracker is not None and tracker.exact
                timings = last_state.get("stage_timings") or {}
                rate_limit_errs = int(timings.get("_rate_limit_errors", 0))
                if stream_error_category == "rate_limit":
                    rate_limit_errs = max(rate_limit_errs, 1)

                # Complete trace with final metrics
                complete_trace(
                    trace_id=trace_id,
                    execution_status=execution_status,
                    total_duration_ms=trace_total_ms,
                    input_tokens=tracker.tokens_input if has_exact else None,
                    output_tokens=tracker.tokens_output if has_exact else None,
                    total_tokens=tracker.total_tokens if has_exact else None,
                    model_used=settings.active_model,
                    metadata={
                        "node_count": 0,  # TODO: Stage 2
                        "task_count": len(last_state.get("task_plan", {}).get("tasks", [])) if last_state.get("task_plan") else 0,
                        "llm_call_count": tracker.llm_calls if tracker is not None else 0,
                        "tool_call_count": 0,  # TODO: Stage 2
                    },
                )
                
                # Emit trace_completed event
                trace_completed_event = {
                    "type": "trace_completed",
                    "trace_id": trace_id,
                    "execution_status": execution_status,
                    "total_duration_ms": trace_total_ms,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                yield f"data: {json.dumps(trace_completed_event)}\n\n"

                record_request(
                    request_id=run_id,
                    completion_status=completion_status,
                    total_duration_ms=total_ms,
                    stage_timings=timings,
                    modalities_used=modalities_used,
                    successfully_processed_modalities=succeeded_mods,
                    failed_modalities=failed_mods,
                    workflow_type=workflow_type,
                    uploaded_file_count=len(raw_files),
                    llm_provider=settings.active_provider,
                    llm_model=settings.active_model,
                    input_tokens=tracker.tokens_input if has_exact else None,
                    output_tokens=tracker.tokens_output if has_exact else None,
                    total_tokens=tracker.total_tokens if has_exact else None,
                    llm_calls=tracker.llm_calls if tracker is not None else 0,
                    rate_limit_errors=rate_limit_errs,
                    error_category=stream_error_category,
                )
            except Exception:
                pass  # Telemetry must never interrupt chat

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})


@router.get("/performance", response_model=PerformanceResponse)
async def performance(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    period: Optional[str] = Query(default="7d"),
    limit: int = Query(default=25, ge=1, le=200),
):
    try:
        return get_performance_metrics(
            start_date=start_date,
            end_date=end_date,
            period=period,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
