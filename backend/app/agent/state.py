from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    messages: List[BaseMessage]
    user_query: str
    raw_files: Dict[str, bytes]            # {filename: raw bytes} — must be in TypedDict so LangGraph keeps it
    extracted_texts: Dict[str, str]        # {filename: extracted_text}
    file_types: Dict[str, str]             # {filename: "image"|"pdf"|"audio"|"text"}
    rag_context: str                       # retrieved RAG chunks
    intent: str                            # detected task type
    detected_urls: List[str]              # URLs found in any extracted text
    plan: List[str]                        # ordered tool step names
    tool_results: Dict[str, Any]          # {tool_name: result_dict}
    needs_clarification: bool
    clarification_question: str
    # Structured ambiguity classification (CLEAR | EMPTY | FILE_NO_TASK | MULTI_INTENT | SCOPE_UNCLEAR)
    ambiguity_type: str
    # LLM confidence in intent classification 0.0–1.0
    intent_confidence: float
    final_response: str
    tokens_input: int
    tokens_output: int
    session_id: Optional[str]
    events: List[Dict[str, Any]]          # SSE events buffer
    # Audio transcription metadata per file: {filename: {language, duration_s, confidence, vad, segments, ...}}
    _audio_metadata: Dict[str, Any]
    # Per-file modality processing status: {filename: {file_type, status, duration_ms, error, chars}}
    modality_statuses: Dict[str, Any]
    # Structured cross-modal fusion result when >= 2 sources/modalities are combined
    fusion_context: Dict[str, Any]
    # Telemetry tracking
    request_id: str
    stage_timings: Dict[str, Any]
    
    # Phase 2 — Task decomposition
    task_plan: Optional[Any]               # TaskPlan object (serialized dict for LangGraph compatibility)
    should_use_task_decomposition: bool    # Whether to use task-based execution
    task_execution_results: Dict[str, Any] # {task_id: result}
