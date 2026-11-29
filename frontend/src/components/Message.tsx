import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Message as MsgType, ToolStep } from "../hooks/useSSEChat";
import { MultimodalProgress } from "./MultimodalProgress";
import { TaskPlanTrace } from "./TaskPlanTrace";
import { FileText, Image as ImageIcon, Music, Paperclip, ChevronDown, ChevronRight, Copy, RefreshCcw, ThumbsUp, ThumbsDown, AlertTriangle, CheckCircle2, Loader2, PlayCircle } from "lucide-react";

/* ── helpers ──────────────────────────────────────────────── */
function getFileIcon(name: string) {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  if (ext === "pdf") return <FileText size={14} className="text-red-400" />;
  if (["mp3", "wav", "m4a"].includes(ext)) return <Music size={14} className="text-blue-400" />;
  if (["jpg", "jpeg", "png", "webp", "gif"].includes(ext)) return <ImageIcon size={14} className="text-emerald-400" />;
  return <Paperclip size={14} className="text-gray-400" />;
}

/* ── Streaming text with word-reveal ─────────────────────── */
function StreamingText({ chunks, done, content }: { chunks?: string[]; done: boolean; content: string }) {
  if (done || !chunks?.length) {
    return (
      <div className="markdown-body">
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    );
  }
  return (
    <div className="markdown-body text-infera-textPrimary/80">
      {chunks.map((chunk, i) => (
        <span key={i} className="animate-[fadeIn_0.1s_ease-out]">{chunk}</span>
      ))}
      <span className="streaming-cursor" />
    </div>
  );
}

/* ── Extracted text card ─────────────────────────────────── */
function ExtractedCard({ entries }: { entries: { file: string; text: string }[] }) {
  const [open, setOpen] = useState(false);
  if (!entries.length) return null;
  return (
    <div className="mb-4 premium-card overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-3 p-3 bg-infera-card hover:bg-infera-cardHover border-none cursor-pointer text-left transition-colors"
      >
        <FileText size={16} className="text-infera-textSecondary" />
        <div className="flex-1 min-w-0">
          <div className="text-[11px] font-semibold text-infera-textSecondary tracking-widest uppercase">
            Document Extraction · {entries.length} file{entries.length > 1 ? "s" : ""}
          </div>
          {!open && (
            <div className="text-[12px] text-infera-textSecondary/70 mt-0.5 truncate">
              {entries[0].text.slice(0, 80)}…
            </div>
          )}
        </div>
        <div className="text-infera-textSecondary">
          {open ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </button>

      {open && (
        <div className="border-t border-infera-border bg-infera-bg2">
          {entries.map((e, i) => (
            <div key={i} className={`p-4 ${i < entries.length - 1 ? "border-b border-infera-border" : ""}`}>
              <div className="flex items-center gap-2 mb-2">
                {getFileIcon(e.file)}
                <span className="text-[12px] font-semibold text-infera-accent2">{e.file}</span>
              </div>
              <pre className="text-[12px] text-infera-textSecondary/90 whitespace-pre-wrap font-mono max-h-[200px] overflow-y-auto custom-scrollbar m-0 bg-transparent border-none p-0">
                {e.text.slice(0, 800)}{e.text.length > 800 ? "\n…" : ""}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ── Agent Workflow / Plan trace ─────────────────────────── */
function AgentWorkflow({ steps }: { steps: ToolStep[] }) {
  const [open, setOpen] = useState(true);
  if (!steps.length) return null;

  const doneCount = steps.filter(s => s.status === "done").length;
  const allDone = doneCount === steps.length;

  const STATUS_UI = {
    pending: { icon: <PlayCircle size={14} />, color: "text-gray-500", bg: "transparent" },
    running: { icon: <Loader2 size={14} className="animate-spin" />, color: "text-infera-accent2", bg: "bg-infera-accent1/5" },
    done:    { icon: <CheckCircle2 size={14} />, color: "text-emerald-500", bg: "bg-emerald-500/5" },
    error:   { icon: <AlertTriangle size={14} />, color: "text-red-500", bg: "bg-red-500/5" },
  };

  return (
    <div className="mb-4 premium-card overflow-hidden border border-infera-accent1/20">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between p-3 bg-infera-bg2/50 hover:bg-infera-bg2 transition-colors border-b border-infera-border"
      >
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-6 h-6 rounded-full bg-infera-accent1/10 text-infera-accent2">
            {allDone ? <CheckCircle2 size={14} className="text-emerald-500" /> : <Loader2 size={14} className="animate-spin" />}
          </div>
          <span className="text-[13px] font-semibold tracking-wide">
            {allDone ? `Agent Workflow Completed` : `Agent Processing (${doneCount}/${steps.length})`}
          </span>
        </div>
        <div className="text-infera-textSecondary">
          {open ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </div>
      </button>

      {open && (
        <div className="bg-[#0A0B10] p-2 flex flex-col">
          {steps.map((s, i) => {
            const st = STATUS_UI[s.status as keyof typeof STATUS_UI] ?? STATUS_UI.pending;
            return (
              <div
                key={i}
                className={`flex items-start gap-3 py-2.5 px-3 rounded-lg animate-[fadeIn_0.3s_ease-out] ${st.bg}`}
              >
                <div className="flex flex-col items-center mt-0.5 w-4">
                  <div className={st.color}>{st.icon}</div>
                  {i < steps.length - 1 && <div className="w-px h-6 bg-infera-border mt-1" />}
                </div>
                <div className="flex-1 min-w-0 flex flex-col">
                  <div className="flex items-center justify-between">
                    <span className={`text-[13px] font-mono ${s.status === 'done' ? 'text-infera-textPrimary/80' : st.color}`}>
                      {s.tool}
                    </span>
                    {s.status === "done" && s.duration_ms !== undefined && (
                      <span className="text-[11px] text-infera-textSecondary font-mono">{s.duration_ms}ms</span>
                    )}
                  </div>
                  {s.status === "running" && (
                    <span className="text-[11px] text-infera-accent2 mt-1">Executing tool...</span>
                  )}
                  {s.status === "done" && s.result_preview && (
                    <div className="text-[11px] text-infera-textSecondary mt-1 truncate max-w-full">
                      ↳ {s.result_preview}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ── Error Card ──────────────────────────────────────────── */
function ErrorCard({ content }: { content: string }) {
  const [open, setOpen] = useState(false);
  const cleanMsg = content.replace("⚠️", "").trim();

  return (
    <div className="premium-card border-red-500/20 bg-[#160a0a] overflow-hidden mb-4 max-w-2xl">
      <div className="p-4 flex items-start gap-3">
        <AlertTriangle size={20} className="text-red-500 shrink-0 mt-0.5" />
        <div className="flex-1">
          <h4 className="text-sm font-semibold text-red-200">Something went wrong</h4>
          <p className="text-[13px] text-red-200/70 mt-1">We couldn't complete this request right now.</p>
          
          <button 
            onClick={() => setOpen(!open)}
            className="text-[11px] font-medium text-red-400 mt-3 hover:text-red-300 transition-colors flex items-center gap-1"
          >
            {open ? "Hide technical details" : "Show technical details"}
          </button>
          
          {open && (
            <div className="mt-3 p-3 bg-red-950/40 rounded border border-red-500/10 text-[12px] font-mono text-red-300/80 break-words">
              {cleanMsg}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ── Cost badge ───────────────────────────────────────────── */
function CostLine({ tokens, estimate }: { tokens: number; estimate: string }) {
  return (
    <div className="flex items-center gap-2 mb-4 text-[11px] font-medium text-infera-textSecondary/60">
      <div className="w-1.5 h-1.5 rounded-full bg-infera-accent2/50" />
      {tokens.toLocaleString()} tokens • {estimate}
    </div>
  );
}

/* ── Main export ──────────────────────────────────────────── */
export function MessageBubble({ msg }: { msg: MsgType }) {
  const isUser = msg.role === "user";

  if (isUser) {
    return (
      <div className="flex flex-col items-end w-full animate-[slideUp_0.3s_ease-out]">
        
        {/* User Attached Files */}
        {msg.files && msg.files.length > 0 && (
          <div className="flex flex-wrap gap-2 justify-end mb-2 max-w-[70%]">
            {msg.files.map((f, i) => (
              <div key={i} className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-infera-card border border-infera-border text-[12px] text-infera-textSecondary">
                {getFileIcon(f)}
                <span className="truncate max-w-[150px]">{f}</span>
              </div>
            ))}
          </div>
        )}
        
        {/* User Text Bubble */}
        {msg.content && (
          <div className="bg-infera-accent1/20 border border-infera-accent1/30 text-infera-textPrimary rounded-2xl rounded-tr-sm px-5 py-3 text-[15px] max-w-[75%] break-words leading-relaxed shadow-sm">
            {msg.content}
          </div>
        )}
      </div>
    );
  }

  /* ── Assistant ── */
  const isDone = !msg.isStreaming;
  const isError = msg.content?.startsWith("⚠️");

  return (
    <div className="flex gap-4 w-full animate-[fadeIn_0.4s_ease-out]">
      {/* AI Avatar */}
      <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-infera-accent1 to-infera-accent3 flex items-center justify-center shrink-0 shadow-md shadow-infera-accent1/20 mt-1">
        <span className="text-white font-bold text-[14px]">I</span>
      </div>

      <div className="flex-1 min-w-0">
        <div className="text-[13px] font-semibold text-infera-textPrimary mb-1 tracking-wide">INFERA AI</div>
        
        {/* Clarification badge */}
        {msg.isFollowup && (
          <div className="inline-flex items-center gap-1.5 text-[12px] text-amber-500 bg-amber-500/10 border border-amber-500/20 rounded-full px-3 py-1 font-medium mb-3">
            <span className="font-bold">?</span> Needs clarification
          </div>
        )}

        {/* ── Multimodal pipeline progress ── */}
        {((msg.modalityStatuses && msg.modalityStatuses.length > 0) || msg.fusionStatus) && (
          <MultimodalProgress
            modalityStatuses={msg.modalityStatuses}
            fusionStatus={msg.fusionStatus}
            isStreaming={msg.isStreaming}
            hasContent={Boolean(msg.content)}
          />
        )}

        {/* ── Extracted text ── */}
        {msg.extractedTexts && msg.extractedTexts.length > 0 && (
          <ExtractedCard entries={msg.extractedTexts} />
        )}

        {/* ── Task Plan Execution (Phase 2) ── */}
        {msg.taskPlan && (
          <TaskPlanTrace taskPlan={msg.taskPlan} isStreaming={msg.isStreaming} />
        )}

        {/* ── Tool chain / plan trace ── */}
        {msg.toolSteps && msg.toolSteps.length > 0 && (
          <AgentWorkflow steps={msg.toolSteps} />
        )}

        {/* ── Error State ── */}
        {isError ? (
          <ErrorCard content={msg.content} />
        ) : (
          /* ── Response text ── */
          <>
            {(msg.content || msg.isStreaming) && (
              <StreamingText
                chunks={msg.chunks}
                done={isDone}
                content={msg.content}
              />
            )}
            
            {/* Three-dot while waiting for first chunk */}
            {msg.isStreaming && !msg.content && (
              <div className="flex gap-1.5 mt-2 h-6 items-center">
                <span className="w-1.5 h-1.5 rounded-full bg-infera-accent2/60 animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="w-1.5 h-1.5 rounded-full bg-infera-accent2/60 animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="w-1.5 h-1.5 rounded-full bg-infera-accent2/60 animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            )}
          </>
        )}

        {/* ── Cost ── */}
        {isDone && msg.cost && <CostLine tokens={msg.cost.tokens} estimate={msg.cost.estimate} />}

        {/* Action Buttons (Only show when done and not an error) */}
        {isDone && !isError && (
          <div className="flex items-center gap-2 mt-4">
            <button className="p-1.5 text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card rounded-md transition-colors" title="Copy">
              <Copy size={14} />
            </button>
            <button className="p-1.5 text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card rounded-md transition-colors" title="Regenerate">
              <RefreshCcw size={14} />
            </button>
            <div className="w-px h-3 bg-infera-border mx-1" />
            <button className="p-1.5 text-infera-textSecondary hover:text-emerald-400 hover:bg-emerald-400/10 rounded-md transition-colors" title="Good response">
              <ThumbsUp size={14} />
            </button>
            <button className="p-1.5 text-infera-textSecondary hover:text-red-400 hover:bg-red-400/10 rounded-md transition-colors" title="Bad response">
              <ThumbsDown size={14} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
