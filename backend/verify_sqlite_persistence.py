#!/usr/bin/env python3
"""
Verification script to confirm event persistence in SQLite with real execution.
Runs a complete request through the graph and verifies events are persisted.
"""
import sqlite3
import uuid
import tempfile
from pathlib import Path

from app.agent.nodes import extract_inputs_node, detect_intent_node, plan_tools_node
from app.agent.state import AgentState
from app.tracing import TraceContext, set_trace_context
from app.tracing.event_logger import set_event_logger, EventLogger
from app.telemetry import init_db, _connect, record_execution_event

def verify_sqlite_persistence():
    """Execute nodes and verify SQLite persistence."""
    
    # Create temp database
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        init_db(db_path)
        
        # Setup tracing
        trace_id = str(uuid.uuid4())
        installation_id = str(uuid.uuid4())
        
        events_persisted = []
        
        def persist_callback(event):
            """Callback to persist events to SQLite"""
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
                    db_path=db_path,
                )
                events_persisted.append(event)
                print(f"  ✓ Persisted: {event.event_type} from {event.component_name}")
            except Exception as e:
                print(f"  ✗ Failed to persist: {e}")
        
        # Set tracing context
        ctx = TraceContext(
            trace_id=trace_id,
            installation_id=installation_id,
            conversation_id="verify-conv",
        )
        set_trace_context(ctx)
        
        # Create logger with persistence callback
        logger = EventLogger(on_event=persist_callback)
        set_event_logger(logger)
        
        print(f"\n{'='*60}")
        print(f"SQLite Persistence Verification")
        print(f"{'='*60}")
        print(f"Trace ID: {trace_id}")
        print(f"Database: {db_path}\n")
        
        # Create initial state
        state: AgentState = {
            "messages": [],
            "user_query": "What is in this document?",
            "raw_files": {
                "test.txt": b"This is test content for verification."
            },
            "extracted_texts": {},
            "file_types": {"test.txt": "text"},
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
            "request_id": "verify-req",
            "stage_timings": {},
            "final_response": "",
            "tokens_input": 0,
            "tokens_output": 0,
            "session_id": "verify-sess",
            "events": [],
            "task_plan": None,
            "should_use_task_decomposition": False,
            "task_execution_results": {},
        }
        
        # Execute nodes
        print("Executing nodes...\n")
        print("1. extract_inputs_node:")
        state = extract_inputs_node(state)
        
        print("\n2. detect_intent_node:")
        state = detect_intent_node(state)
        
        print("\n3. plan_tools_node:")
        state = plan_tools_node(state)
        
        # Verify SQLite persistence
        print(f"\n{'='*60}")
        print("Verification Results")
        print(f"{'='*60}\n")
        
        conn = _connect(db_path)
        try:
            cursor = conn.cursor()
            
            # Query all events for this trace
            cursor.execute(
                """
                SELECT event_id, event_type, component_name, duration_ms, status
                FROM execution_events
                WHERE trace_id = ?
                ORDER BY event_id
                """,
                (trace_id,)
            )
            rows = cursor.fetchall()
            
            print(f"Total events persisted: {len(rows)}\n")
            
            # Group by event type
            event_counts = {}
            for row in rows:
                event_type = row[1]
                event_counts[event_type] = event_counts.get(event_type, 0) + 1
            
            print("Event Types Captured:")
            for event_type, count in sorted(event_counts.items()):
                print(f"  - {event_type}: {count}")
            
            # Verify specific events
            print("\nDetailed Event Log:")
            for row in rows:
                event_id, event_type, component_name, duration_ms, status = row
                duration_str = f"{duration_ms:.1f}ms" if duration_ms else "N/A"
                print(f"  [{component_name:20}] {event_type:25} ({duration_str:8} {status})")
            
            # Verification checks
            print(f"\nVerification Checks:")
            
            check1 = len(rows) >= 6, "Events persisted: At least 6 events"
            check2 = all(r[2] in ('extract_inputs', 'detect_intent', 'plan_tools', 'llm_groq') for r in rows), "All events from expected components"
            check3 = any(r[1] == 'NODE_STARTED' for r in rows), "NODE_STARTED events present"
            check4 = any(r[1] == 'NODE_COMPLETED' for r in rows), "NODE_COMPLETED events present"
            check5 = any(r[1] == 'LLM_CALL_STARTED' for r in rows), "LLM_CALL_STARTED events present"
            
            checks = [check1, check2, check3, check4, check5]
            
            for i, (passed, description) in enumerate(checks, 1):
                status = "[PASS]" if passed else "[FAIL]"
                print(f"  {status}: {description}")
            
            all_passed = all(c[0] for c in checks)
            
            print(f"\n{'='*60}")
            if all_passed:
                print("[SUCCESS] All verification checks PASSED")
                print("SQLite persistence working correctly!")
            else:
                print("[FAILED] Some verification checks FAILED")
            print(f"{'='*60}\n")
            
            return all_passed
            
        finally:
            conn.close()

if __name__ == "__main__":
    success = verify_sqlite_persistence()
    exit(0 if success else 1)
