import json
import time
import uuid
from typing import List, Optional

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import StreamingResponse

from ..agent.graph import agent_graph
from ..agent.state import AgentState
from ..config import settings

router = APIRouter()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_PDF_TYPES = {"application/pdf"}
ALLOWED_AUDIO_TYPES = {"audio/mpeg", "audio/wav", "audio/mp4", "audio/x-m4a", "audio/ogg", "audio/flac"}
MAX_BYTES = settings.max_file_size_mb * 1024 * 1024


def _classify_file(content_type: str, filename: str) -> str:
    if content_type in ALLOWED_IMAGE_TYPES or filename.lower().endswith((".jpg", ".jpeg", ".png")):
        return "image"
    if content_type in ALLOWED_PDF_TYPES or filename.lower().endswith(".pdf"):
        return "pdf"
    if content_type in ALLOWED_AUDIO_TYPES or filename.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac")):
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
    files: List[UploadFile] = File(default=[]),
):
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
        "final_response": "",
        "tokens_input": 0,
        "tokens_output": 0,
        "session_id": session_id,
        "events": [],
    }

    async def event_stream():
        """
        Stream SSE events progressively as each LangGraph node completes.
        Using graph.stream(stream_mode='values') yields the full accumulated state
        after each node, so even if a later node crashes, earlier events (like
        'extracted') are still sent to the client.
        """
        emitted_count = 0
        try:
            for step in agent_graph.stream(initial_state, stream_mode="values"):
                all_events = step.get("events", [])
                for event in all_events[emitted_count:]:
                    yield f"data: {json.dumps(event)}\n\n"
                emitted_count = len(all_events)
        except Exception as exc:
            error_event = {"type": "error", "message": str(exc), "recoverable": False}
            yield f"data: {json.dumps(error_event)}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})
