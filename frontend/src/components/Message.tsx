import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Message as MsgType } from "../hooks/useSSEChat";

/* ── helpers ──────────────────────────────────────────────── */
const FILE_ICON: Record<string, string> = {
  pdf: "📄", mp3: "🎵", wav: "🎵", m4a: "🎵", jpg: "🖼️", jpeg: "🖼️", png: "🖼️",
};
function icon(name: string) {
  return FILE_ICON[name.split(".").pop()?.toLowerCase() ?? ""] ?? "📎";
}

/* ── Streaming text with word-reveal ─────────────────────── */
function StreamingText({ chunks, done, content }: { chunks?: string[]; done: boolean; content: string }) {
  if (done || !chunks?.length) {
    return (
      <div className="md" style={{ fontSize: 15, lineHeight: 1.78 }}>
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    );
  }
  return (
    <div style={{ fontSize: 15, lineHeight: 1.78, color: "#d4d4d4", whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
      {chunks.map((chunk, i) => (
        <span key={i} className="stream-chunk">{chunk}</span>
      ))}
      <span className="cursor" />
    </div>
  );
}

/* ── Extracted text card ─────────────────────────────────── */
function ExtractedCard({ entries }: { entries: { file: string; text: string }[] }) {
  const [open, setOpen] = useState(false);
  if (!entries.length) return null;
  return (
    <div style={{ marginBottom: 12, borderRadius: 12, border: "1px solid #1f1f2e", overflow: "hidden" }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: "100%", display: "flex", alignItems: "center", gap: 10,
          padding: "10px 14px", background: "#141420",
          border: "none", cursor: "pointer", textAlign: "left",
        }}
      >
        <span style={{ fontSize: 14 }}>📄</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 11, color: "#555", textTransform: "uppercase", letterSpacing: "0.08em", fontWeight: 600 }}>
            Extracted Text · {entries.length} file{entries.length > 1 ? "s" : ""}
          </div>
          {!open && (
            <div style={{ fontSize: 12, color: "#666", marginTop: 2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 380 }}>
              {entries[0].text.slice(0, 80)}…
            </div>
          )}
        </div>
        <span style={{ color: "#444", fontSize: 12, flexShrink: 0 }}>{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div style={{ borderTop: "1px solid #1f1f2e" }}>
          {entries.map((e, i) => (
            <div key={i} style={{ padding: "12px 14px", borderBottom: i < entries.length - 1 ? "1px solid #1a1a28" : "none", background: "#0f0f1a" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
                <span style={{ fontSize: 13 }}>{icon(e.file)}</span>
                <span style={{ fontSize: 12, color: "#818cf8", fontWeight: 600 }}>{e.file}</span>
              </div>
              <pre style={{
                fontSize: 12, color: "#777", lineHeight: 1.65,
                whiteSpace: "pre-wrap", wordBreak: "break-word",
                fontFamily: "monospace", maxHeight: 220, overflowY: "auto",
                margin: 0,
              }}>{e.text.slice(0, 800)}{e.text.length > 800 ? "\n…" : ""}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ── Plan trace / tool chain ─────────────────────────────── */
type ToolStep = { tool: string; status: string; duration_ms?: number };
function PlanCard({ steps }: { steps: ToolStep[] }) {
  const [open, setOpen] = useState(true);
  if (!steps.length) return null;

  const doneCount = steps.filter(s => s.status === "done").length;
  const allDone   = doneCount === steps.length;

  const STATUS: Record<string, { icon: string; color: string; bg: string }> = {
    pending: { icon: "○", color: "#444",    bg: "transparent" },
    running: { icon: "●", color: "#818cf8", bg: "rgba(129,140,248,0.08)" },
    done:    { icon: "✓", color: "#34d399", bg: "rgba(52,211,153,0.07)" },
    error:   { icon: "✗", color: "#f87171", bg: "rgba(248,113,113,0.07)" },
  };

  return (
    <div style={{ marginBottom: 12, borderRadius: 12, border: "1px solid #1f1f2e", overflow: "hidden" }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between",
          padding: "10px 14px", background: "#141420", border: "none", cursor: "pointer",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {/* spinning / done indicator */}
          {allDone ? (
            <span style={{ width: 18, height: 18, borderRadius: "50%", background: "rgba(52,211,153,0.15)", border: "1.5px solid #34d399", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 10, color: "#34d399" }}>✓</span>
          ) : (
            <span style={{ width: 18, height: 18, borderRadius: "50%", border: "1.5px solid #818cf8", borderTopColor: "transparent", display: "inline-block", animation: "spin 0.8s linear infinite" }} />
          )}
          <span style={{ fontSize: 12, color: "#888", fontWeight: 500 }}>
            {allDone ? `Completed ${doneCount} steps` : `Running step ${doneCount + 1} of ${steps.length}`}
          </span>
        </div>
        <span style={{ fontSize: 11, color: "#444" }}>{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div style={{ background: "#0f0f1a", padding: "6px 0" }}>
          {steps.map((s, i) => {
            const st = STATUS[s.status] ?? STATUS.pending;
            return (
              <div
                key={i}
                className="step-enter"
                style={{
                  display: "flex", alignItems: "center", gap: 10,
                  padding: "7px 14px",
                  background: st.bg,
                  animationDelay: `${i * 0.06}s`, opacity: 0,
                }}
              >
                {/* connector line */}
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", flexShrink: 0, width: 18 }}>
                  {i > 0 && <div style={{ width: 1, height: 6, background: "#222", marginBottom: 2 }} />}
                  <span style={{ color: st.color, fontSize: 12, fontWeight: 700, lineHeight: 1 }}>{st.icon}</span>
                  {i < steps.length - 1 && <div style={{ width: 1, height: 6, background: "#222", marginTop: 2 }} />}
                </div>
                <span style={{ fontSize: 13, color: s.status === "done" ? "#ccc" : s.status === "running" ? "#818cf8" : "#555", fontFamily: "monospace", flex: 1 }}>
                  {s.tool}
                </span>
                {s.status === "running" && (
                  <span style={{ fontSize: 11, color: "#818cf8" }}>running…</span>
                )}
                {s.status === "done" && s.duration_ms !== undefined && (
                  <span style={{ fontSize: 11, color: "#444" }}>{s.duration_ms}ms</span>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ── Cost badge ───────────────────────────────────────────── */
function CostLine({ tokens, estimate }: { tokens: number; estimate: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 14 }}>
      <span style={{ width: 6, height: 6, borderRadius: "50%", background: "#818cf8", flexShrink: 0 }} />
      <span style={{ fontSize: 11, color: "#555" }}>{tokens.toLocaleString()} tokens · {estimate}</span>
    </div>
  );
}

/* ── Main export ──────────────────────────────────────────── */
export function MessageBubble({ msg }: { msg: MsgType }) {
  const isUser = msg.role === "user";

  if (isUser) {
    return (
      <div className="msg-in" style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", marginBottom: 28 }}>
        {msg.files && msg.files.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "flex-end", marginBottom: 8 }}>
            {msg.files.map((f, i) => (
              <div key={i} style={{
                background: "#161622", border: "1px solid #2a2a3a",
                borderRadius: 20, padding: "6px 14px",
                fontSize: 13, color: "#aaa",
                display: "flex", alignItems: "center", gap: 6,
              }}>
                <span>{icon(f)}</span>
                <span style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f}</span>
              </div>
            ))}
          </div>
        )}
        {msg.content && (
          <div style={{
            background: "#1a1a2a", border: "1px solid #2a2a3a",
            borderRadius: 20, borderTopRightRadius: 4,
            padding: "12px 18px", fontSize: 15, color: "#e3e3e3",
            maxWidth: "75%", wordBreak: "break-word", lineHeight: 1.65,
          }}>
            {msg.content}
          </div>
        )}
      </div>
    );
  }

  /* ── Assistant ── */
  const isDone = !msg.isStreaming;

  return (
    <div className="msg-in" style={{ display: "flex", gap: 14, marginBottom: 32, alignItems: "flex-start" }}>
      {/* Star avatar */}
      <div style={{ flexShrink: 0, width: 30, height: 30, marginTop: 2 }}>
        <svg viewBox="0 0 24 24" style={{ width: 28, height: 28 }}>
          <defs>
            <linearGradient id="aGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#4285f4"/>
              <stop offset="50%" stopColor="#9b59b6"/>
              <stop offset="100%" stopColor="#e91e8c"/>
            </linearGradient>
          </defs>
          <path fill="url(#aGrad)" d="M12 2C12 2 13.8 8.5 19 10C13.8 11.5 12 18 12 18C12 18 10.2 11.5 5 10C10.2 8.5 12 2 12 2Z"/>
          <path fill="url(#aGrad)" d="M5 4C5 4 5.9 7.5 8.5 8.5C5.9 9.5 5 13 5 13C5 13 4.1 9.5 1.5 8.5C4.1 7.5 5 4 5 4Z" opacity="0.6"/>
        </svg>
      </div>

      <div style={{ flex: 1, minWidth: 0 }}>
        {/* Clarification badge */}
        {msg.isFollowup && (
          <div style={{
            display: "inline-flex", alignItems: "center", gap: 6,
            fontSize: 12, color: "#f59e0b",
            background: "rgba(245,158,11,0.08)", border: "1px solid rgba(245,158,11,0.2)",
            borderRadius: 20, padding: "3px 12px", marginBottom: 12,
          }}>
            <span>?</span> Needs clarification
          </div>
        )}

        {/* ── Extracted text ── */}
        {msg.extractedTexts && msg.extractedTexts.length > 0 && (
          <ExtractedCard entries={msg.extractedTexts} />
        )}

        {/* ── Tool chain / plan trace ── */}
        {msg.toolSteps && msg.toolSteps.length > 0 && (
          <PlanCard steps={msg.toolSteps} />
        )}

        {/* ── Cost ── */}
        {msg.cost && <CostLine tokens={msg.cost.tokens} estimate={msg.cost.estimate} />}

        {/* ── Response text ── */}
        {(msg.content || msg.isStreaming) && (
          <StreamingText
            chunks={msg.chunks}
            done={isDone}
            content={msg.content}
          />
        )}

        {/* Three-dot while waiting for first chunk */}
        {msg.isStreaming && !msg.content && (
          <div style={{ paddingTop: 4 }}>
            <span className="dot" /><span className="dot" /><span className="dot" />
          </div>
        )}
      </div>
    </div>
  );
}
