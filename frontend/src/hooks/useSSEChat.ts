import { useCallback, useRef, useState, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";
import { sendMessage, SSEEvent } from "../api/client";
import { storage, Conversation } from "../utils/storage";

/**
 * Get or generate persistent Installation ID.
 * Stored in localStorage, used to track the same user across sessions.
 */
function getOrGenerateInstallationId(): string {
  const key = "installation_id";
  let id = localStorage.getItem(key);
  if (!id) {
    id = uuidv4();
    localStorage.setItem(key, id);
  }
  return id;
}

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
  timestamp?: number;  // When message was created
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
  const installationId = useRef(getOrGenerateInstallationId());  // Persistent installation ID
  const activeRequestId = useRef<string | null>(null);  // Track active SSE request
  const abortControllerRef = useRef<AbortController | null>(null);  // Cancel active request
  const hasInitialized = useRef(false);  // Prevent double-load on mount
  const previousConversationId = useRef<string | null | undefined>(null);  // Track if conversation changed

  // Load conversation on mount or when conversationId changes
  useEffect(() => {
    // If the conversation ID changed from previous, we need to reload
    if (previousConversationId.current !== conversationId) {
      previousConversationId.current = conversationId;
      hasInitialized.current = false;
    }

    if (hasInitialized.current && !conversationId) {
      // User clicked "New Chat" - already initialized, don't reload
      return;
    }

    hasInitialized.current = true;

    if (conversationId) {
      // Explicit conversation ID from URL - load it
      const conversation = storage.getConversation(conversationId);
      if (conversation) {
        setMessages(conversation.messages);
        setCurrentConversationId(conversationId);
        storage.setCurrentConversationId(conversationId);
      } else {
        // Conversation not found, start fresh
        setMessages([]);
        setCurrentConversationId(null);
        storage.clearCurrentConversationId();
      }
    } else {
      // No conversation ID from URL - either new chat or restore last
      const currentId = storage.getCurrentConversationId();
      if (currentId && storage.hasMessages(currentId)) {
        // Restore last conversation
        const conversation = storage.getConversation(currentId);
        if (conversation) {
          setMessages(conversation.messages);
          setCurrentConversationId(currentId);
        } else {
          // Last conversation was deleted, start fresh
          setMessages([]);
          setCurrentConversationId(null);
          storage.clearCurrentConversationId();
        }
      } else {
        // Start completely fresh
        setMessages([]);
        setCurrentConversationId(null);
        storage.clearCurrentConversationId();
      }
    }
  }, [conversationId]);

  // Cleanup effect: Cancel SSE if component unmounts or conversation changes
  useEffect(() => {
    return () => {
      // Don't cancel on unmount - let the request complete
      // Only cancel when explicitly triggering New Chat
    };
  }, []);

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
      if (isLoading || !query.trim()) return;
      setIsLoading(true);

      // Cancel any previous SSE request
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
      abortControllerRef.current = new AbortController();
      const currentRequestId = uuidv4();
      activeRequestId.current = currentRequestId;

      // CRITICAL: Ensure conversation exists BEFORE adding messages
      let conversationId = currentConversationId;
      if (!conversationId) {
        // Create conversation immediately
        conversationId = uuidv4();
        const title = storage.generateTitle(query);
        const newConversation: Conversation = {
          id: conversationId,
          title,
          createdAt: Date.now(),
          updatedAt: Date.now(),
          messages: [],
          messageCount: 0,
          version: 1,
        };
        storage.saveConversation(newConversation);
        setCurrentConversationId(conversationId);
        storage.setCurrentConversationId(conversationId);
      }

      const userMsg: Message = {
        id: uuidv4(),
        role: "user",
        content: query,
        timestamp: Date.now(),
        files: files.map((f) => f.name),
      };
      
      const assistantMsg: Message = {
        id: uuidv4(),
        role: "assistant",
        content: "",
        timestamp: Date.now(),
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
      
      // Add messages to state
      setMessages((prev) => [...prev, userMsg, assistantMsg]);

      try {
        await sendMessage(query, files, sessionId.current, (event: SSEEvent) => {
          // CRITICAL: Verify this event belongs to the current request
          if (activeRequestId.current !== currentRequestId) {
            console.debug("Ignoring stale SSE event from previous request");
            return;
          }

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
            // Save conversation after response is complete - use the established ID
            setMessages((msgs) => {
              const conv = storage.getConversation(conversationId!);
              if (conv) {
                conv.messages = msgs;
                conv.updatedAt = Date.now();
                storage.saveConversation(conv);
              }
              return msgs;
            });
          }
        }, installationId.current);
      } catch (err: unknown) {
        // Don't update if request was cancelled or belongs to old request
        if (activeRequestId.current === currentRequestId) {
          if (err instanceof Error && err.name !== 'AbortError') {
            updateLastAssistant((m) => ({
              ...m,
              content: `⚠️ Connection error: ${err.message}`,
              isStreaming: false,
            }));
          }
          setIsLoading(false);
          // Save conversation even after error
          setMessages((msgs) => {
            const conv = storage.getConversation(conversationId!);
            if (conv) {
              conv.messages = msgs;
              conv.updatedAt = Date.now();
              storage.saveConversation(conv);
            }
            return msgs;
          });
        }
      }
    },
    [isLoading, updateLastAssistant]
  );

  // Start a new conversation - CRITICAL: Must cancel active requests
  const startNewChat = useCallback(() => {
    // Cancel any active SSE request immediately
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    abortControllerRef.current = null;
    activeRequestId.current = null;

    // Clear all state decisively
    setMessages([]);
    setCurrentConversationId(null);
    setIsLoading(false);  // Stop loading indicator
    
    // Clear storage and refs
    storage.clearCurrentConversationId();
    hasInitialized.current = false;  // Reset so next mount loads fresh
    previousConversationId.current = null;
  }, []);

  // Load a specific conversation
  const loadConversation = useCallback((id: string) => {
    const conversation = storage.getConversation(id);
    if (conversation) {
      setMessages(conversation.messages);
      setCurrentConversationId(id);
      storage.setCurrentConversationId(id);
      hasInitialized.current = true;  // Mark as initialized
      previousConversationId.current = id;  // Track the loaded ID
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
