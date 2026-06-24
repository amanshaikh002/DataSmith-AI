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
    final_response: str
    tokens_input: int
    tokens_output: int
    session_id: Optional[str]
    events: List[Dict[str, Any]]          # SSE events buffer
