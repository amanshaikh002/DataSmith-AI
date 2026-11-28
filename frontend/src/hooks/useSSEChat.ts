import { useCallback, useRef, useState, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";
import { sendMessage, SSEEvent } from "../api/client";
import { storage, Conversation } from "../utils/storage";

export type ToolStep = {
  tool: string;
  status: "pending" | "running" | "done" | "error";
  duration_ms?: number;
  result_preview?: string;
};

export type ModalityStatus = {
  file: string;
  file_type: "image" | "pdf" | "audio" | "text" | "url";
  status: "pending" | "processing" | "done" | "error";
  duration_ms?: number;
  error?: string;
};

export type FusionStatus = {
  status: "running" | "done" | "error";
  modalities: string[];
  source_count?: number;
  correlations_count?: number;
  contradictions_count?: number;
  duration_ms?: number;
  error?: string;
};

export type Task = {
  task_id: string;
  task_name: string;
  description: string;
  task_type: string;
  status: "pending" | "running" | "completed" | "failed" | "skipped" | string;
  tool: string;
  duration_ms?: number;
  error?: string;
  result_summary?: string;
  dependencies?: string[];
};

export type TaskPlan = {
  plan_id: string;
  total_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  skipped_tasks: number;
  overall_status: string;
  total_duration_ms?: number;
  tasks?: Task[];
};

export type Message = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  chunks?: string[];          // raw SSE chunks for stream animation
  files?: string[];
  extractedTexts?: { file: string; text: string }[];
  modalityStatuses?: ModalityStatus[];
  fusionStatus?: FusionStatus;
  planSteps?: string[];
  toolSteps?: ToolStep[];
  taskPlan?: TaskPlan;         // Phase 2: Task execution plan
  cost?: { tokens: number; estimate: string };
  isStreaming?: boolean;
  isFollowup?: boolean;
};

function inferModalityType(file: File): ModalityStatus["file_type"] {
  const name = file.name.toLowerCase();
  if (file.type === "application/pdf" || name.endsWith(".pdf")) return "pdf";
  if (file.type.startsWith("image/") || /\.(jpg|jpeg|png|gif|webp)$/.test(name)) return "image";
  if (file.type.startsWith("audio/") || /\.(mp3|wav|m4a|ogg|flac|webm)$/.test(name)) return "audio";
  return "text";
}

export function useSSEChat(conversationId?: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(conversationId || null);
  const sessionId = useRef(uuidv4());

  // Load conversation on mount if ID provided
  useEffect(() => {
    if (conversationId) {
      const conversation = storage.getConversation(conversationId);
      if (conversation) {
        setMessages(conversation.messages);
        setCurrentConversationId(conversationId);
        storage.setCurrentConversationId(conversationId);
      }
    } else {
      // Check if there's a current conversation in storage
      const currentId = storage.getCurrentConversationId();
      if (currentId) {
        const conversation = storage.getConversation(currentId);
        if (conversation) {
          setMessages(conversation.messages);
          setCurrentConversationId(currentId);
        }
      }
    }
  }, [conversationId]);

  // Save conversation to localStorage
  const saveConversation = useCallback((title?: string) => {
    if (!currentConversationId) {
      // Create new conversation
      const newId = uuidv4();
      const newConversation: Conversation = {
        id: newId,
        title: title || "New Chat",
        createdAt: Date.now(),
        updatedAt: Date.now(),
        messages: messages
      };
      storage.saveConversation(newConversation);
      setCurrentConversationId(newId);
      storage.setCurrentConversationId(newId);
    } else {
      // Update existing conversation
      const existing = storage.getConversation(currentConversationId);
      if (existing) {
        existing.messages = messages;
        existing.updatedAt = Date.now();
        if (title) {
          existing.title = title;
        }
        storage.saveConversation(existing);
      }
    }
  }, [currentConversationId, messages]);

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
        modalityStatuses: files.map((f) => ({
          file: f.name,
          file_type: inferModalityType(f),
          status: "pending",
        })),
        planSteps: [],
        toolSteps: [],
        isStreaming: true,
      };
      setMessages((prev) => [...prev, userMsg, assistantMsg]);

      // Generate title from first user message if this is a new conversation
      if (!currentConversationId && messages.length === 0) {
        const title = storage.generateTitle(query);
        setTimeout(() => saveConversation(title), 100);
      }

      try {
        await sendMessage(query, files, sessionId.current, (event: SSEEvent) => {
          if (event.type === "modality_progress") {
            updateLastAssistant((m) => {
              const existing = m.modalityStatuses ?? [];
              const idx = existing.findIndex((item) => item.file === event.file);
              const nextItem: ModalityStatus = {
                file: event.file,
                file_type: (event.file_type as ModalityStatus["file_type"]) || "text",
                status: event.status,
                duration_ms: event.duration_ms,
                error: event.error,
              };
              const updated = idx >= 0
                ? existing.map((item, i) => (i === idx ? nextItem : item))
                : [...existing, nextItem];
              return { ...m, modalityStatuses: updated };
            });
          } else if (event.type === "fusion_status") {
            updateLastAssistant((m) => ({
              ...m,
              fusionStatus: {
                status: event.status,
                modalities: event.modalities,
                source_count: event.source_count,
                correlations_count: event.correlations_count,
                contradictions_count: event.contradictions_count,
                duration_ms: event.duration_ms,
                error: event.error,
              },
            }));
          } else if (event.type === "extracted") {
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
          } else if (event.type === "usage" && event.exact) {
            updateLastAssistant((m) => ({
              ...m,
              cost: {
                tokens: event.total_tokens,
                estimate: `${event.tokens_input} in / ${event.tokens_output} out (${event.llm_calls} LLM call${event.llm_calls === 1 ? "" : "s"})`,
              },
            }));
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
          } else if (event.type === "plan_created") {
            // Phase 2: Task decomposition
            updateLastAssistant((m) => ({
              ...m,
              taskPlan: {
                plan_id: event.plan_id,
                total_tasks: event.total_tasks,
                completed_tasks: 0,
                failed_tasks: 0,
                skipped_tasks: 0,
                overall_status: "in_progress",
                tasks: event.tasks || [],
              },
            }));
          } else if (event.type === "task_started") {
            updateLastAssistant((m) => {
              if (!m.taskPlan) return m;
              return {
                ...m,
                taskPlan: {
                  ...m.taskPlan,
                  tasks: (m.taskPlan.tasks || []).map((t) =>
                    t.task_id === event.task_id ? { ...t, status: "running" } : t
                  ),
                },
              };
            });
          } else if (event.type === "task_completed") {
            updateLastAssistant((m) => {
              if (!m.taskPlan) return m;
              const updatedTasks = (m.taskPlan.tasks || []).map((t) =>
                t.task_id === event.task_id
                  ? { ...t, status: "completed", duration_ms: event.duration_ms }
                  : t
              );
              return {
                ...m,
                taskPlan: {
                  ...m.taskPlan,
                  tasks: updatedTasks,
                  completed_tasks: m.taskPlan.completed_tasks + 1,
                },
              };
            });
          } else if (event.type === "task_failed") {
            updateLastAssistant((m) => {
              if (!m.taskPlan) return m;
              const updatedTasks = (m.taskPlan.tasks || []).map((t) =>
                t.task_id === event.task_id
                  ? { ...t, status: "failed", error: event.error_category }
                  : t
              );
              return {
                ...m,
                taskPlan: {
                  ...m.taskPlan,
                  tasks: updatedTasks,
                  failed_tasks: m.taskPlan.failed_tasks + 1,
                },
              };
            });
          } else if (event.type === "task_skipped") {
            updateLastAssistant((m) => {
              if (!m.taskPlan) return m;
              const updatedTasks = (m.taskPlan.tasks || []).map((t) =>
                t.task_id === event.task_id
                  ? { ...t, status: "skipped", error: event.reason }
                  : t
              );
              return {
                ...m,
                taskPlan: {
                  ...m.taskPlan,
                  tasks: updatedTasks,
                  skipped_tasks: m.taskPlan.skipped_tasks + 1,
                },
              };
            });
          } else if (event.type === "plan_completed") {
            updateLastAssistant((m) => {
              if (!m.taskPlan) return m;
              return {
                ...m,
                taskPlan: {
                  ...m.taskPlan,
                  completed_tasks: event.completed_tasks,
                  failed_tasks: event.failed_tasks,
                  skipped_tasks: event.skipped_tasks,
                  total_duration_ms: event.total_duration_ms,
                  overall_status: event.overall_status,
                },
              };
            });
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
            // Save conversation after response is complete
            saveConversation();
          }
        });
      } catch (err: unknown) {
        updateLastAssistant((m) => ({
          ...m,
          content: `⚠️ Connection error: ${err instanceof Error ? err.message : String(err)}`,
          isStreaming: false,
        }));
        setIsLoading(false);
        saveConversation();
      }
    },
    [isLoading, updateLastAssistant, currentConversationId, messages.length, saveConversation]
  );

  // Start a new conversation
  const startNewChat = useCallback(() => {
    setMessages([]);
    setCurrentConversationId(null);
    storage.clearCurrentConversationId();
  }, []);

  // Load a specific conversation
  const loadConversation = useCallback((id: string) => {
    const conversation = storage.getConversation(id);
    if (conversation) {
      setMessages(conversation.messages);
      setCurrentConversationId(id);
      storage.setCurrentConversationId(id);
    }
  }, []);

  // Rename current conversation
  const renameConversation = useCallback((newTitle: string) => {
    if (currentConversationId) {
      storage.renameConversation(currentConversationId, newTitle);
    }
  }, [currentConversationId]);

  // Delete current conversation
  const deleteConversation = useCallback((id: string) => {
    storage.deleteConversation(id);
    if (currentConversationId === id) {
      startNewChat();
    }
  }, [currentConversationId, startNewChat]);

  return { 
    messages, 
    isLoading, 
    submit, 
    sessionId: sessionId.current,
    currentConversationId,
    startNewChat,
    loadConversation,
    renameConversation,
    deleteConversation
  };
}
