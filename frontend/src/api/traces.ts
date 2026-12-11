/**
 * Flight Recorder API client
 * Provides typed access to trace retrieval endpoints
 */

export interface EventSummary {
  total_events: number;
  by_type: Record<string, number>;
}

export interface TraceSummary {
  trace_id: string;
  conversation_id: string | null;
  query_summary: string | null;
  execution_status: string;
  start_time: string;
  end_time: string | null;
  total_duration_ms: number | null;
  model_used: string | null;
  total_tokens: number | null;
  event_summary: EventSummary;
}

export interface TraceDetails extends TraceSummary {
  installation_id: string;
  input_tokens: number | null;
  output_tokens: number | null;
  total_steps: number | null;
  node_count: number | null;
  llm_call_count: number | null;
  tool_call_count: number | null;
}

export interface ExecutionEvent {
  event_id: string;
  event_type: string;
  component_name: string;
  timestamp: string;
  duration_ms: number | null;
  status: string | null;
  metadata: Record<string, any>;
  error_message: string | null;
}

export interface PaginationMetadata {
  total: number;
  limit: number;
  offset: number;
  returned: number;
}

export interface TraceListResponse {
  status: string;
  data: TraceSummary[];
  pagination: PaginationMetadata;
  error: string | null;
}

export interface TraceDetailsResponse {
  status: string;
  data: TraceDetails;
  error: string | null;
}

export interface TraceEventsResponse {
  status: string;
  data: ExecutionEvent[];
  pagination: PaginationMetadata;
  error: string | null;
}

/**
 * Fetch traces for an installation
 */
export async function fetchTraces(
  installationId: string,
  options?: {
    conversationId?: string;
    limit?: number;
    offset?: number;
  }
): Promise<TraceListResponse> {
  const params = new URLSearchParams();
  params.append("installation_id", installationId);
  if (options?.conversationId) {
    params.append("conversation_id", options.conversationId);
  }
  if (options?.limit) {
    params.append("limit", String(options.limit));
  }
  if (options?.offset !== undefined) {
    params.append("offset", String(options.offset));
  }

  const response = await fetch(`/api/traces?${params.toString()}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch traces: ${response.status}`);
  }

  return response.json() as Promise<TraceListResponse>;
}

/**
 * Fetch details for a single trace
 */
export async function fetchTraceDetails(
  traceId: string,
  installationId: string
): Promise<TraceDetailsResponse> {
  const params = new URLSearchParams();
  params.append("installation_id", installationId);

  const response = await fetch(`/api/traces/${traceId}?${params.toString()}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch trace details: ${response.status}`);
  }

  return response.json() as Promise<TraceDetailsResponse>;
}

/**
 * Fetch events for a trace
 */
export async function fetchTraceEvents(
  traceId: string,
  installationId: string,
  options?: {
    limit?: number;
    offset?: number;
    eventType?: string;
  }
): Promise<TraceEventsResponse> {
  const params = new URLSearchParams();
  params.append("installation_id", installationId);
  if (options?.limit) {
    params.append("limit", String(options.limit));
  }
  if (options?.offset !== undefined) {
    params.append("offset", String(options.offset));
  }
  if (options?.eventType) {
    params.append("event_type", options.eventType);
  }

  const response = await fetch(
    `/api/traces/${traceId}/events?${params.toString()}`
  );
  if (!response.ok) {
    throw new Error(`Failed to fetch trace events: ${response.status}`);
  }

  return response.json() as Promise<TraceEventsResponse>;
}
