# Phase 3 Stage 3: Trace Retrieval API Reference

## Base URL
```
http://localhost:8000/api
```

## Authentication
No authentication required. Scoping by `installation_id` parameter.

## Response Format
All responses follow a consistent structure:

```json
{
  "status": "ok|error",
  "data": <response_data>,
  "pagination": <pagination_metadata> | null,
  "error": null | "<error_message>"
}
```

---

## Endpoint 1: List Traces

### Request
```
GET /api/traces?installation_id={installation_id}[&conversation_id={conversation_id}][&limit={limit}][&offset={offset}]
```

### Parameters

| Parameter | Type | Required | Default | Constraints | Description |
|-----------|------|----------|---------|-------------|-------------|
| installation_id | string | Yes | — | UUID format | Installation to retrieve traces for |
| conversation_id | string | No | None | UUID format | Filter to specific conversation |
| limit | integer | No | 50 | 1-500 | Traces per page |
| offset | integer | No | 0 | ≥0 | Pagination offset |

### Response

**Status:** 200 OK

```json
{
  "status": "ok",
  "data": [
    {
      "trace_id": "550e8400-e29b-41d4-a716-446655440000",
      "conversation_id": "550e8400-e29b-41d4-a716-446655440001",
      "query_summary": "What is the capital of France?",
      "execution_status": "success",
      "start_time": "2025-01-26T10:00:00.123456Z",
      "end_time": "2025-01-26T10:00:05.654321Z",
      "total_duration_ms": 5531.0,
      "model_used": "gpt-4",
      "total_tokens": 1250,
      "event_summary": {
        "total_events": 6,
        "by_type": {
          "NODE_STARTED": 2,
          "NODE_COMPLETED": 2,
          "LLM_CALL_STARTED": 1,
          "LLM_CALL_COMPLETED": 1
        }
      }
    }
  ],
  "pagination": {
    "total": 42,
    "limit": 50,
    "offset": 0,
    "returned": 20
  },
  "error": null
}
```

### Error Responses

**Status:** 422 Unprocessable Entity
- Missing or invalid `installation_id`
- Invalid parameter types or values
- limit > 500 or limit < 1
- offset < 0

```json
{
  "detail": [
    {
      "loc": ["query", "installation_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**Status:** 500 Internal Server Error
- Database connection failure
- Unexpected server error

```json
{
  "status": "error",
  "data": null,
  "pagination": null,
  "error": "Failed to retrieve traces"
}
```

### Examples

#### Example 1: List all traces for installation
```bash
curl "http://localhost:8000/api/traces?installation_id=550e8400-e29b-41d4-a716-446655440000"
```

#### Example 2: List traces for specific conversation
```bash
curl "http://localhost:8000/api/traces?installation_id=550e8400-e29b-41d4-a716-446655440000&conversation_id=550e8400-e29b-41d4-a716-446655440001"
```

#### Example 3: Pagination - second page
```bash
curl "http://localhost:8000/api/traces?installation_id=550e8400-e29b-41d4-a716-446655440000&limit=20&offset=20"
```

---

## Endpoint 2: Get Trace Details

### Request
```
GET /api/traces/{trace_id}?installation_id={installation_id}
```

### Parameters

| Parameter | Type | In | Required | Constraints | Description |
|-----------|------|-----|----------|-------------|-------------|
| trace_id | string | path | Yes | UUID format | Trace to retrieve |
| installation_id | string | query | Yes | UUID format | Installation (ownership verification) |

### Response

**Status:** 200 OK

```json
{
  "status": "ok",
  "data": {
    "trace_id": "550e8400-e29b-41d4-a716-446655440000",
    "installation_id": "550e8400-e29b-41d4-a716-446655440100",
    "conversation_id": "550e8400-e29b-41d4-a716-446655440001",
    "execution_status": "success",
    "start_time": "2025-01-26T10:00:00.123456Z",
    "end_time": "2025-01-26T10:00:05.654321Z",
    "total_duration_ms": 5531.0,
    "model_used": "gpt-4",
    "input_tokens": 500,
    "output_tokens": 750,
    "total_tokens": 1250,
    "total_steps": 10,
    "node_count": 3,
    "llm_call_count": 1,
    "tool_call_count": 0,
    "event_summary": {
      "total_events": 6,
      "by_type": {
        "NODE_STARTED": 2,
        "NODE_COMPLETED": 2,
        "LLM_CALL_STARTED": 1,
        "LLM_CALL_COMPLETED": 1
      }
    }
  },
  "error": null
}
```

### Error Responses

**Status:** 404 Not Found
- Trace does not exist, OR
- Trace exists but belongs to different installation (ownership mismatch)

Returns 404 for both cases to prevent data existence confirmation leaks.

```json
{
  "detail": "Trace not found"
}
```

**Status:** 422 Unprocessable Entity
- Missing or invalid parameters

```json
{
  "detail": [
    {
      "loc": ["query", "installation_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### Examples

#### Example 1: Get trace details
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000?installation_id=550e8400-e29b-41d4-a716-446655440100"
```

#### Example 2: Access control - wrong installation (returns 404)
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000?installation_id=99999999-9999-9999-9999-999999999999"
# Returns: 404 Not Found - does not confirm trace exists in other installation
```

---

## Endpoint 3: Get Trace Events

### Request
```
GET /api/traces/{trace_id}/events?installation_id={installation_id}[&limit={limit}][&offset={offset}][&event_type={event_type}]
```

### Parameters

| Parameter | Type | In | Required | Default | Constraints | Description |
|-----------|------|-----|----------|---------|-------------|-------------|
| trace_id | string | path | Yes | — | UUID format | Trace whose events to retrieve |
| installation_id | string | query | Yes | — | UUID format | Installation (ownership verification) |
| limit | integer | query | No | 100 | 1-1000 | Events per page |
| offset | integer | query | No | 0 | ≥0 | Pagination offset |
| event_type | string | query | No | None | Valid event type | Filter by event type |

### Valid Event Types
- `NODE_STARTED` - LangGraph node execution started
- `NODE_COMPLETED` - LangGraph node completed
- `NODE_FAILED` - LangGraph node failed
- `TASK_STARTED` - Async task started
- `TASK_COMPLETED` - Async task completed
- `TASK_FAILED` - Async task failed
- `TASK_SKIPPED` - Async task skipped
- `LLM_CALL_STARTED` - LLM API call started
- `LLM_CALL_COMPLETED` - LLM API call completed
- `TOOL_CALL_STARTED` - Tool/function call started
- `TOOL_CALL_COMPLETED` - Tool/function call completed

### Response

**Status:** 200 OK

```json
{
  "status": "ok",
  "data": [
    {
      "event_id": "550e8400-e29b-41d4-a716-446655440000:000001",
      "event_type": "NODE_STARTED",
      "component_name": "extract_inputs",
      "timestamp": "2025-01-26T10:00:00.123456Z",
      "duration_ms": 150.0,
      "status": "success",
      "metadata": {
        "files_extracted": 1,
        "chunks_retrieved": 5
      },
      "error_message": null
    },
    {
      "event_id": "550e8400-e29b-41d4-a716-446655440000:000002",
      "event_type": "NODE_COMPLETED",
      "component_name": "extract_inputs",
      "timestamp": "2025-01-26T10:00:00.273456Z",
      "duration_ms": 150.0,
      "status": "success",
      "metadata": {
        "files_extracted": 1,
        "chunks_retrieved": 5
      },
      "error_message": null
    }
  ],
  "pagination": {
    "total": 42,
    "limit": 100,
    "offset": 0,
    "returned": 20
  },
  "error": null
}
```

### Metadata Field (Event-Specific)

The `metadata` field contains event-specific data. Sensitive keys are filtered out for security:

**Allowed (Returned) Fields:**
- duration_ms, status, file_count, files_extracted
- chunks_retrieved, tools_executed, plan, intent
- confidence, ambiguity_type, modality, modalities
- token_count, task_count, completed_tasks, failed_tasks
- skipped_tasks, preview, task_id, reason

**Filtered (Never Returned) Fields:**
- api_key, password, secret, token, credential, auth, key
- Any key containing "secret", "password", "api", "key" (case-insensitive)

Long strings (>500 chars) in metadata are truncated with "..." suffix.

### Error Responses

**Status:** 404 Not Found
- Trace does not exist, OR
- Trace exists but belongs to different installation

```json
{
  "detail": "Trace not found"
}
```

**Status:** 422 Unprocessable Entity
- Missing or invalid parameters
- limit > 1000 or limit < 1
- offset < 0
- Invalid event_type value

### Examples

#### Example 1: Get all events for a trace
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000/events?installation_id=550e8400-e29b-41d4-a716-446655440100"
```

#### Example 2: Get NODE_STARTED events only
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000/events?installation_id=550e8400-e29b-41d4-a716-446655440100&event_type=NODE_STARTED"
```

#### Example 3: Pagination - second page of events (100 per page)
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000/events?installation_id=550e8400-e29b-41d4-a716-446655440100&limit=100&offset=100"
```

#### Example 4: LLM call events with large limit
```bash
curl "http://localhost:8000/api/traces/550e8400-e29b-41d4-a716-446655440000/events?installation_id=550e8400-e29b-41d4-a716-446655440100&event_type=LLM_CALL_COMPLETED&limit=500"
```

---

## HTTP Status Codes

| Status | Meaning | Endpoints |
|--------|---------|-----------|
| 200 | Success | All |
| 404 | Not Found | Details, Events (trace doesn't exist or ownership mismatch) |
| 422 | Validation Error | All (invalid parameters) |
| 500 | Internal Error | All (database or server error) |

---

## Rate Limiting
No rate limiting currently implemented. For production, consider adding request throttling.

---

## Pagination Behavior

### How It Works
- **offset:** 0-based starting index
- **limit:** Maximum results to return
- **total:** Total matching results (across all pages)
- **returned:** Actual results in this response

### Calculating Next Page
```
next_offset = offset + returned
if next_offset < total:
  # More pages available
  fetch with offset=next_offset
else:
  # No more pages
```

### Examples
- **Page 1:** offset=0, limit=20 → returns items 0-19
- **Page 2:** offset=20, limit=20 → returns items 20-39
- **Page 3:** offset=40, limit=20 → returns items 40-59

---

## Data Safety

### Installation Isolation
- Each endpoint requires `installation_id` parameter
- Returns 404 (not 403) if data belongs to different installation
- Prevents inferring existence of data in other installations

### Sensitive Data Filtering
- Event metadata automatically sanitized
- API keys, passwords, secrets never returned
- Prevents accidental credential leakage

### SQL Injection Prevention
- All queries use parameterized queries (?)
- No string interpolation
- Safe against malformed input

---

## Performance Tips

### For Large Result Sets
1. Use pagination: Don't fetch all results at once
2. Filter by conversation_id: Narrows scope if applicable
3. Filter by event_type: Reduces events returned

### Query Optimization
- Traces indexed by installation_id, conversation_id, start_time
- Events indexed by trace_id, timestamp
- Queries execute in < 200ms typical (< 500ms p99)

---

## Troubleshooting

### "field required" error
```json
{
  "detail": [
    {
      "loc": ["query", "installation_id"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```
**Fix:** Add required `installation_id` parameter

### "value is not a valid integer" error
```json
{
  "detail": [
    {
      "loc": ["query", "limit"],
      "msg": "value is not a valid integer",
      "type": "type_error.integer"
    }
  ]
}
```
**Fix:** Ensure limit/offset are integers (not strings like "abc")

### 404 response
- Trace ID doesn't exist, OR
- installation_id doesn't match trace's installation (security check)

**Fix:** Verify trace_id and installation_id are correct

### Empty data array
- No traces match the installation/conversation filter, OR
- No events match the trace/event_type filter

**Fix:** Check filters, may need broader search

---

## Schema Definitions

### TraceSummary
```python
{
  trace_id: str
  conversation_id: Optional[str]
  query_summary: Optional[str]
  execution_status: str  # "success", "failure", "in_progress"
  start_time: str  # ISO 8601 timestamp
  end_time: Optional[str]  # ISO 8601 timestamp
  total_duration_ms: Optional[float]
  model_used: Optional[str]
  total_tokens: Optional[int]
  event_summary: TraceEventsSummary
}
```

### TraceDetails
```python
{
  trace_id: str
  installation_id: str
  conversation_id: Optional[str]
  execution_status: str
  start_time: str
  end_time: Optional[str]
  total_duration_ms: Optional[float]
  model_used: Optional[str]
  input_tokens: Optional[int]
  output_tokens: Optional[int]
  total_tokens: Optional[int]
  total_steps: Optional[int]
  node_count: Optional[int]
  llm_call_count: Optional[int]
  tool_call_count: Optional[int]
  event_summary: TraceEventsSummary
}
```

### ExecutionEventData
```python
{
  event_id: str
  event_type: str
  component_name: str
  timestamp: str  # ISO 8601
  duration_ms: Optional[float]
  status: Optional[str]
  metadata: dict  # Sanitized - no sensitive keys
  error_message: Optional[str]
}
```

### PaginationMetadata
```python
{
  total: int  # Total matching results
  limit: int  # Results per page
  offset: int  # Starting offset
  returned: int  # Results in this response
}
```

---

## Version
API Version: 1.0.0 (Phase 3 Stage 3)  
Last Updated: January 26, 2025
