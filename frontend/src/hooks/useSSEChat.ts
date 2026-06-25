import { useCallback, useRef, useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { sendMessage, SSEEvent } from "../api/client";

export type ToolStep = {
  tool: string;
  status: "pending" | "running" | "done" | "error";
  duration_ms?: number;
  result_preview?: string;
};

export type Message = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  chunks?: string[];          // raw SSE chunks for stream animation
  files?: string[];
  extractedTexts?: { file: string; text: string }[];
  planSteps?: string[];
  toolSteps?: ToolStep[];
  cost?: { tokens: number; estimate: string };
  isStreaming?: boolean;
  isFollowup?: boolean;
};

export function useSSEChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const sessionId = useRef(uuidv4());

  const updateLastAssistant = useCallback((updater: (msg: Message) => Message) => {
    setMessages((prev) => {
      const last = prev[prev.length - 1];
      if (last?.role === "assistant") {
        return [...prev.slice(0, -1), updater(last)];
      }
      return prev;
    });
  }, []);

  const submit = useCallback(
    async (query: string, files: File[]) => {
      if (isLoading) return;
      setIsLoading(true);

      const userMsg: Message = {
        id: uuidv4(),
        role: "user",
        content: query,
        files: files.map((f) => f.name),
      };
      const assistantMsg: Message = {
        id: uuidv4(),
        role: "assistant",
        content: "",
        extractedTexts: [],
        planSteps: [],
        toolSteps: [],
        isStreaming: true,
      };
      setMessages((prev) => [...prev, userMsg, assistantMsg]);

      try {
        await sendMessage(query, files, sessionId.current, (event: SSEEvent) => {
          if (event.type === "extracted") {
            updateLastAssistant((m) => ({
              ...m,
              extractedTexts: [...(m.extractedTexts ?? []), { file: event.file, text: event.text }],
            }));
          } else if (event.type === "plan") {
            updateLastAssistant((m) => ({
              ...m,
              planSteps: event.steps,
              toolSteps: event.steps.map((s) => ({ tool: s, status: "pending" })),
            }));
          } else if (event.type === "cost") {
            updateLastAssistant((m) => ({ ...m, cost: { tokens: event.tokens, estimate: event.estimate } }));
          } else if (event.type === "tool_start") {
            updateLastAssistant((m) => ({
              ...m,
              toolSteps: (m.toolSteps ?? []).map((s) =>
                s.tool === event.tool ? { ...s, status: "running" } : s
              ),
            }));
          } else if (event.type === "tool_done") {
            updateLastAssistant((m) => ({
              ...m,
              toolSteps: (m.toolSteps ?? []).map((s) =>
                s.tool === event.tool
                  ? { ...s, status: "done", duration_ms: event.duration_ms, result_preview: event.result_preview }
                  : s
              ),
            }));
          } else if (event.type === "stream_chunk") {
            updateLastAssistant((m) => ({
              ...m,
              content: m.content + event.content,
              chunks: [...(m.chunks ?? []), event.content],
            }));
          } else if (event.type === "final") {
            updateLastAssistant((m) => ({ ...m, content: event.content, chunks: undefined }));
          } else if (event.type === "followup") {
            updateLastAssistant((m) => ({ ...m, content: event.question, isFollowup: true, isStreaming: false }));
          } else if (event.type === "error") {
            updateLastAssistant((m) => ({
              ...m,
              content: m.content || `⚠️ ${event.message}`,
            }));
          } else if (event.type === "done") {
            updateLastAssistant((m) => ({ ...m, isStreaming: false }));
            setIsLoading(false);
          }
        });
      } catch (err: unknown) {
        updateLastAssistant((m) => ({
          ...m,
          content: `⚠️ Connection error: ${err instanceof Error ? err.message : String(err)}`,
          isStreaming: false,
        }));
        setIsLoading(false);
      }
    },
    [isLoading, updateLastAssistant]
  );

  return { messages, isLoading, submit, sessionId: sessionId.current };
}
