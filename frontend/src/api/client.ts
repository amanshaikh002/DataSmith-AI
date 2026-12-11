export async function sendMessage(
  query: string,
  files: File[],
  sessionId: string,
  onEvent: (event: SSEEvent) => void,
  installationId?: string
): Promise<void> {
  const formData = new FormData();
  formData.append("query", query);
  formData.append("session_id", sessionId);
  if (installationId) {
    formData.append("installation_id", installationId);
  }
  files.forEach((f) => formData.append("files", f));

  const response = await fetch("/api/chat", { method: "POST", body: formData });
  if (!response.ok) throw new Error(`Server error: ${response.status}`);

  const reader = response.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          const event: SSEEvent = JSON.parse(line.slice(6));
          onEvent(event);
        } catch {
          // skip malformed lines
        }
      }
    }
  }
}

export type SSEEvent =
  | { type: "modality_progress"; file: string; file_type: string; status: "processing" | "done" | "error"; duration_ms?: number; error?: string }
  | { type: "fusion_status"; status: "running" | "done" | "error"; modalities: string[]; source_count?: number; correlations_count?: number; contradictions_count?: number; duration_ms?: number; error?: string }
  | { type: "extracted"; file: string; text: string; file_type?: string; duration_ms?: number }
  | { type: "followup"; question: string }
  | { type: "plan"; steps: string[] }
  | { type: "cost"; tokens: number; estimate: string }
  | { type: "usage"; tokens_input: number; tokens_output: number; total_tokens: number; llm_calls: number; exact: boolean }
  | { type: "tool_start"; tool: string }
  | { type: "tool_done"; tool: string; result_preview: string; duration_ms: number }
  | { type: "plan_created"; plan_id: string; total_tasks: number; tasks?: any[]; reasoning?: string }
  | { type: "task_started"; task_id: string; task_name: string }
  | { type: "task_completed"; task_id: string; task_name: string; duration_ms: number; result_summary?: string }
  | { type: "task_failed"; task_id: string; task_name: string; error_category: string }
  | { type: "task_skipped"; task_id: string; reason: string }
  | { type: "plan_completed"; plan_id: string; total_tasks: number; completed_tasks: number; failed_tasks: number; skipped_tasks: number; total_duration_ms: number; overall_status: string }
  | { type: "stream_chunk"; content: string }
  | { type: "final"; content: string }
  | { type: "error"; message: string; recoverable: boolean }
  | { type: "done" };
