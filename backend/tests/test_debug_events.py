"""Debug test to check event logging"""
import time
import uuid
from app.tracing import TraceContext, set_trace_context, get_trace_context, get_event_logger, set_event_logger
from app.tracing.event_logger import EventLogger, Event
from app.agent.nodes import plan_tools_node
from app.agent.state import AgentState


def test_event_logger_works():
    """Test basic event logger functionality"""
    events = []
    
    def callback(event: Event):
        print(f"Event received: {event.event_type}")
        events.append(event)
    
    # Create logger and set it globally
    logger = EventLogger(on_event=callback)
    set_event_logger(logger)
    
    # Set up trace context
    trace_id = str(uuid.uuid4())
    ctx = TraceContext(
        trace_id=trace_id,
        installation_id="test",
        conversation_id="test-conv",
    )
    set_trace_context(ctx)
    
    # Verify we can retrieve them
    assert get_trace_context() is not None, "Trace context not set"
    assert get_event_logger() is not None, "Event logger not set"
    
    # Test logging an event directly
    logger.log_node_started("test_node")
    time.sleep(0.1)
    logger.log_node_completed("test_node", duration_ms=100.0)
    
    print(f"Events captured: {len(events)}")
    for e in events:
        print(f"  - {e.event_type} from {e.component_name}")
    
    assert len(events) >= 2, f"Expected at least 2 events, got {len(events)}"


def test_plan_tools_node_with_logger():
    """Test plan_tools_node with event logger"""
    events = []
    
    def callback(event: Event):
        print(f"Event received: {event.event_type}")
        events.append(event)
    
    # Setup
    logger = EventLogger(on_event=callback)
    set_event_logger(logger)
    
    trace_id = str(uuid.uuid4())
    ctx = TraceContext(trace_id=trace_id, installation_id="test")
    set_trace_context(ctx)
    
    # Execute node
    state: AgentState = {
        "messages": [],
        "user_query": "Summarize",
        "raw_files": {},
        "extracted_texts": {},
        "file_types": {},
        "rag_context": "",
        "intent": "summarize",
        "detected_urls": [],
        "plan": ["extract_text"],
        "tool_results": {},
        "needs_clarification": False,
        "clarification_question": "",
        "ambiguity_type": "CLEAR",
        "intent_confidence": 0.9,
        "_audio_metadata": {},
        "modality_statuses": {},
        "fusion_context": {},
        "request_id": "test-req",
        "stage_timings": {},
        "final_response": "",
        "tokens_input": 0,
        "tokens_output": 0,
        "session_id": "test-sess",
        "events": [],
        "task_plan": None,
        "should_use_task_decomposition": False,
        "task_execution_results": {},
    }
    
    result = plan_tools_node(state)
    
    print(f"Events captured: {len(events)}")
    for e in events:
        print(f"  - {e.event_type} from {e.component_name}")
    
    assert len(events) >= 2, f"Expected at least 2 events, got {len(events)}"


if __name__ == "__main__":
    test_event_logger_works()
    test_plan_tools_node_with_logger()
