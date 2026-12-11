# Phase 3 Stage 3 - Architecture Inspection Report

## 1. Existing Database Schema

### Core Tables

#### `traces` table
```
trace_id TEXT PRIMARY KEY
installation_id TEXT NOT NULL (FK → installations.installation_id)
conversation_id TEXT (nullable, groups traces by conversation)
request_id TEXT (nullable, links to external request tracking)
query_summary TEXT (safe summary, never raw prompt)
execution_status TEXT (required: 'success', 'partial', 'failed', 'cancelled')
start_time TEXT (ISO 8601)
end_time TEXT (nullable until trace complete)
total_duration_ms REAL (populated on trace complete)
model_used TEXT (LLM model name)
input_tokens INTEGER
output_tokens INTEGER
total_tokens INTEGER
total_steps INTEGER
node_count INTEGER
task_count INTEGER
llm_call_count INTEGER
tool_call_count INTEGER
```

**Indexes**: 
- `idx_traces_installation_id` (required for filtering by installation)
- `idx_traces_conversation_id` (supports conversation filtering)
- `idx_traces_start_time` (supports ordering by time)

#### `execution_events` table
```
event_id TEXT PRIMARY KEY
trace_id TEXT NOT NULL (FK → traces.trace_id)
event_type TEXT ('NODE_STARTED', 'NODE_COMPLETED', 'NODE_FAILED', 'LLM_CALL_*', 'TOOL_*', 'TASK_*')
component_name TEXT (node name, tool name, 'llm_provider')
timestamp TEXT (ISO 8601)
duration_ms REAL (nullable for STARTED events)
status TEXT (success, failed, etc.)
metadata TEXT (JSON, safe metadata only)
error_message TEXT (nullable, only on failure)
```

**Indexes**:
- `idx_events_trace_id` (required for event retrieval)
- `idx_events_timestamp` (supports time-based queries)

#### `installations` table
```
installation_id TEXT PRIMARY KEY (client-generated UUID)
first_seen TEXT (ISO 8601)
last_seen TEXT (ISO 8601)
total_traces INTEGER DEFAULT 0
```

**Purpose**: Track unique client installations for data scoping.

### Supporting Tables (Existing)

#### `node_executions` table
Detailed node-level execution metrics (created but currently populated minimally):
- trace_id, node_name, start_time, end_time, duration_ms, status
- input_summary, output_summary (safe summaries only)

#### `llm_calls` table
LLM-specific metrics:
- trace_id, provider, model, start_time, end_time, duration_ms
- input_tokens, output_tokens, total_tokens
- status, fallback_attempted, error_message

#### `task_executions` table
Task-level metrics:
- trace_id, task_id, task_name, start_time, end_time, duration_ms
- status, dependencies (JSON), result_summary (safe), error_message

---

## 2. Existing Installation & Conversation ID Handling

### Installation ID
- **Source**: `installation_id` form parameter in `/api/chat`
- **Type**: Client-generated UUID string
- **Purpose**: Data scoping for multi-tenant installations
- **NOT Authentication**: No login/signup; treated as data partitioning only
- **Default**: `"unknown"` if not provided
- **Persistence**: Recorded in TraceContext at request time

### Conversation ID
- **Source**: `session_id` form parameter in `/api/chat` (or auto-generated)
- **Type**: String UUID
- **Purpose**: Groups traces belonging to a single conversation
- **Relationship**: Multiple traces can share one `conversation_id`
- **Relationship**: Multiple conversations can share one `installation_id`

### Existing Conversation Persistence
Currently tracked via:
- `session_id` in AgentState
- `conversation_id` in TraceContext
- Stored in traces table as FK

No separate conversation CRUD API exists; conversations are implicit groupings of traces.

---

## 3. Existing API Patterns

### Response Structure
All API endpoints follow this convention:
```python
{
  "status": "ok" | "error",
  "data": <response_data> | null,
  "error": <error_message> | null,
  "pagination": {  # if applicable
    "total": <int>,
    "limit": <int>,
    "offset": <int>,
    "returned": <int>
  }
}
```

### Error Handling
- 404 for missing resources
- 400 for bad requests
- 500 for server errors (with generic message, never stack traces)

### Query Parameter Conventions
- `limit` and `offset` for pagination (defaults: limit=50, offset=0)
- `sort` for ordering (default: descending by time)
- Optional filtering parameters

### HTTPException Usage
```python
from fastapi import HTTPException

raise HTTPException(status_code=404, detail="Trace not found")
raise HTTPException(status_code=400, detail="Invalid parameter")
```

---

## 4. Proposed Trace Retrieval API Endpoints

### Endpoint 1: List Traces (`GET /api/traces`)

**Purpose**: Retrieve trace history for an installation/conversation

**Query Parameters**:
- `installation_id` (required): Filter by installation
- `conversation_id` (optional): Filter by conversation within installation
- `limit` (optional, default=50, max=500): Pagination limit
- `offset` (optional, default=0): Pagination offset

**Response**:
```python
{
  "status": "ok",
  "data": [
    {
      "trace_id": "abc123...",
      "conversation_id": "sess-456...",
      "query_summary": "What is in this document?",
      "execution_status": "success",
      "start_time": "2025-01-26T10:30:00Z",
      "end_time": "2025-01-26T10:30:15Z",
      "total_duration_ms": 15000,
      "model_used": "gpt-4",
      "total_tokens": 1250,
      "event_count": 12,
      "event_types": {
        "NODE_STARTED": 3,
        "NODE_COMPLETED": 3,
        "LLM_CALL_STARTED": 1,
        "LLM_CALL_COMPLETED": 1
      }
    },
    ...
  ],
  "pagination": {
    "total": 42,
    "limit": 50,
    "offset": 0,
    "returned": 10
  }
}
```

**Database Query Strategy**:
- Use `idx_traces_installation_id` to filter by installation
- Optionally use `idx_traces_conversation_id` for conversation filter
- Use `idx_traces_start_time` for ordering (newest first)
- Avoid loading all events per trace (use subquery for event counts)
- Use LIMIT/OFFSET for pagination

### Endpoint 2: Trace Details (`GET /api/traces/{trace_id}`)

**Purpose**: Retrieve full metadata for one trace

**Query Parameters**:
- `installation_id` (required): For ownership verification

**Response**:
```python
{
  "status": "ok",
  "data": {
    "trace_id": "abc123...",
    "installation_id": "inst-789...",
    "conversation_id": "sess-456...",
    "execution_status": "success",
    "start_time": "2025-01-26T10:30:00Z",
    "end_time": "2025-01-26T10:30:15Z",
    "total_duration_ms": 15000,
    "model_used": "gpt-4",
    "input_tokens": 500,
    "output_tokens": 750,
    "total_tokens": 1250,
    "total_steps": 5,
    "node_count": 3,
    "llm_call_count": 1,
    "tool_call_count": 0,
    "event_summary": {
      "total_events": 8,
      "by_type": {
        "NODE_STARTED": 3,
        "NODE_COMPLETED": 3,
        "LLM_CALL_STARTED": 1,
        "LLM_CALL_COMPLETED": 1
      }
    }
  }
}
```

**Database Query Strategy**:
- Query traces table by trace_id
- Verify installation_id ownership (before returning data)
- Return 404 if trace not found or installation mismatch
- Count events by type using GROUP BY

### Endpoint 3: Trace Events (`GET /api/traces/{trace_id}/events`)

**Purpose**: Retrieve all events for one trace

**Query Parameters**:
- `installation_id` (required): For ownership verification
- `limit` (optional, default=100, max=1000): Pagination
- `offset` (optional, default=0): Pagination offset
- `event_type` (optional): Filter by event type

**Response**:
```python
{
  "status": "ok",
  "data": [
    {
      "event_id": "abc123:000001",
      "event_type": "NODE_STARTED",
      "component_name": "extract_inputs",
      "timestamp": "2025-01-26T10:30:00Z",
      "duration_ms": null,
      "status": null,
      "metadata": {}
    },
    {
      "event_id": "abc123:000002",
      "event_type": "NODE_COMPLETED",
      "component_name": "extract_inputs",
      "timestamp": "2025-01-26T10:30:01Z",
      "duration_ms": 1000,
      "status": "success",
      "metadata": {
        "files_extracted": 1,
        "status": "done"
      }
    },
    ...
  ],
  "pagination": {
    "total": 12,
    "limit": 100,
    "offset": 0,
    "returned": 12
  }
}
```

**Database Query Strategy**:
- Verify trace ownership (via FK to installation_id through traces table)
- Query execution_events by trace_id
- Order by timestamp, event_id (stable sort)
- Apply pagination via LIMIT/OFFSET
- Parse metadata JSON only if safe (no raw prompts, keys, content)

---

## 5. Data Safety Guarantees

### Never Returned in Traces or Events
- Raw user prompts or queries
- Raw extracted document/image/audio content
- Full API responses from external services
- API keys or authentication credentials
- Personally identifiable information
- Internal stack traces or debug info

### Safe to Return
- Anonymized query summaries (via `query_summary` field)
- Event types and component names
- Execution status and timing metrics
- Token counts (high-level, no detailed token IDs)
- Anonymized metadata (file counts, modality types, not names)
- Error messages (generic, provider-agnostic)

### Metadata Safety
Currently stored as JSON in `execution_events.metadata`. Must audit before API return:
- Remove any keys that could contain sensitive data
- Whitelist safe metadata keys: duration_ms, file_count, status, etc.
- Strip or truncate any string values > 1KB

---

## 6. Installation Ownership Verification

**Pattern**:
```python
# Step 1: Get trace
trace = conn.execute(
    "SELECT * FROM traces WHERE trace_id = ?", 
    (trace_id,)
).fetchone()

if not trace:
    raise HTTPException(status_code=404, detail="Trace not found")

# Step 2: Verify ownership
if trace["installation_id"] != installation_id:
    raise HTTPException(status_code=404, detail="Trace not found")  # Don't expose ownership leak

# Step 3: Return data
return trace
```

**Important**: Return 404 (not 403) even on ownership mismatch, to avoid confirming existence of other installations' traces.

---

## 7. Files to Modify

### New Files
- `backend/app/api/trace_routes.py` - Trace retrieval endpoints
- `backend/app/models/trace_schemas.py` - Pydantic models for responses
- `backend/tests/test_phase3_stage3_trace_apis.py` - Tests

### Modified Files
- `backend/app/api/routes.py` - Register trace_routes router
- `backend/app/main.py` - Ensure router is included

---

## 8. Implementation Notes

### N+1 Query Avoidance
For trace list endpoint:
```python
# BAD: N+1 queries
traces = conn.execute("SELECT * FROM traces WHERE installation_id = ?", (inst_id,)).fetchall()
for trace in traces:
    count = conn.execute("SELECT COUNT(*) FROM execution_events WHERE trace_id = ?", (trace['trace_id'],)).fetchone()

# GOOD: Single query with subquery
cursor.execute("""
    SELECT t.*,
           (SELECT COUNT(*) FROM execution_events WHERE trace_id = t.trace_id) as event_count
    FROM traces t
    WHERE t.installation_id = ?
    ORDER BY t.start_time DESC
    LIMIT ? OFFSET ?
""", (inst_id, limit, offset))
```

### Pagination Consistency
- Always return both total and returned counts
- Use `LIMIT ? OFFSET ?` with parameterized queries
- Ensure stable sort (order by timestamp, then event_id)

### Error Handling
- Never return raw SQLite errors to client
- Catch all exceptions, log internally, return generic message
- Handle malformed UUIDs gracefully
- Handle missing query parameters with sensible defaults

---

## Conclusion

**Architecture is sound**. All required tables exist with proper indexes. Installation and conversation filtering are already in place. API conventions are established and consistent. Ready to proceed with implementation.

**Risk**: None. All changes are additive (new endpoints) with no modifications to existing tables or APIs.
