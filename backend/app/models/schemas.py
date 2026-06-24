from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class SSEEvent(BaseModel):
    type: str
    data: Dict[str, Any] = {}


class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None


class ToolResult(BaseModel):
    tool: str
    result: Any
    duration_ms: float
    error: Optional[str] = None


class EvaluationLog(BaseModel):
    run_id: str
    session_id: Optional[str]
    tools_planned: List[str]
    tools_executed: List[str]
    latency_ms: float
    tokens_input: int
    tokens_output: int
    cost_usd: float
    clarification_needed: bool
    success: bool
