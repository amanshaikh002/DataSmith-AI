export async function sendMessage(
  query: string,
  files: File[],
  sessionId: string,
  onEvent: (event: SSEEvent) => void
): Promise<void> {
  const formData = new FormData();
  formData.append("query", query);
  formData.append("session_id", sessionId);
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
  | { type: "extracted"; file: string; text: string; duration_ms?: number }
  | { type: "followup"; question: string }
  | { type: "plan"; steps: string[] }
  | { type: "cost"; tokens: number; estimate: string }
  | { type: "tool_start"; tool: string }
  | { type: "tool_done"; tool: string; result_preview: string; duration_ms: number }
  | { type: "stream_chunk"; content: string }
  | { type: "final"; content: string }
  | { type: "error"; message: string; recoverable: boolean }
  | { type: "done" };
