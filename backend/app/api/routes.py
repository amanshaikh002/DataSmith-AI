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
    return {"status": "ok", "model": settings.groq_model, "provider": "groq"}


@router.post("/chat")
async def chat(
    query: str = Form(default=""),
    session_id: Optional[str] = Form(default=None),
    files: List[UploadFile] = File(default=[]),
):
    run_id = str(uuid.uuid4())
    if not session_id:
        session_id = run_id

    file_bytes: dict = {}
    file_types: dict = {}

    for upload in files:
        raw = await upload.read()
        if len(raw) > MAX_BYTES:
            continue  # silently skip oversized files
        ftype = _classify_file(upload.content_type or "", upload.filename or "")
        file_bytes[upload.filename] = raw
        file_types[upload.filename] = ftype

    initial_state: AgentState = {
        "messages": [],
        "user_query": query,
        "extracted_texts": {},
        "file_types": file_types,
        "rag_context": "",
        "intent": "",
        "detected_urls": [],
        "plan": [],
        "tool_results": {},
        "needs_clarification": False,
        "clarification_question": "",
        "final_response": "",
        "tokens_input": 0,
        "tokens_output": 0,
        "session_id": session_id,
        "events": [],
        "_file_bytes": file_bytes,  # transient, not part of TypedDict
    }

    async def event_stream():
        t0 = time.time()
        try:
            final_state = agent_graph.invoke(initial_state)
            for event in final_state.get("events", []):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:
            error_event = {"type": "error", "message": str(exc), "recoverable": False}
            yield f"data: {json.dumps(error_event)}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})
