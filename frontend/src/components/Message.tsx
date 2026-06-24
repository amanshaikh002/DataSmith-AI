import ReactMarkdown from "react-markdown";
import { Message as MsgType } from "../hooks/useSSEChat";
import { ExtractedPanel } from "./ExtractedPanel";
import { PlanTrace } from "./PlanTrace";
import { CostBadge } from "./CostBadge";

const EXT_ICON: Record<string, string> = {
  pdf: "📄", mp3: "🎵", wav: "🎵", m4a: "🎵",
  jpg: "🖼️", jpeg: "🖼️", png: "🖼️",
};
function fileIcon(name: string) {
  return EXT_ICON[name.split(".").pop()?.toLowerCase() ?? ""] ?? "📎";
}

export function MessageBubble({ msg }: { msg: MsgType }) {
  const isUser = msg.role === "user";

  /* ── User message ─────────────────────────────────────────── */
  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[72%] rounded-2xl rounded-tr-sm bg-purple-glow/20 border border-purple-mid/25 px-4 py-3 text-sm text-purple-faint">
          {msg.content && <p className="leading-relaxed">{msg.content}</p>}
          {msg.files && msg.files.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {msg.files.map((f, i) => (
                <span
                  key={i}
                  className="inline-flex items-center gap-1 rounded-full bg-purple-glow/20 border border-purple-mid/20 px-2.5 py-0.5 text-xs text-purple-light"
                >
                  {fileIcon(f)} {f}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  /* ── Assistant message ────────────────────────────────────── */
  return (
    <div className="flex justify-start">
      <div className="max-w-[85%] w-full">

        {/* Avatar + name row */}
        <div className="flex items-center gap-2 mb-2">
          <div className="w-6 h-6 rounded-full bg-purple-mid/20 border border-purple-mid/30 flex items-center justify-center flex-shrink-0">
            <span className="text-purple-light text-[10px] font-bold">✦</span>
          </div>
          <span className="text-purple-light text-xs font-semibold">Data-Smith AI</span>
          {msg.isStreaming && (
            <span className="w-1.5 h-1.5 rounded-full bg-purple-mid animate-pulse-dot ml-0.5" />
          )}
          {msg.isFollowup && (
            <span className="text-[10px] text-amber-400 bg-amber-400/10 border border-amber-400/20 rounded-full px-2 py-0.5 ml-1">
              needs clarification
            </span>
          )}
        </div>

        {/* Extracted text */}
        {msg.extractedTexts && msg.extractedTexts.length > 0 && (
          <ExtractedPanel entries={msg.extractedTexts} />
        )}

        {/* Plan trace */}
        {msg.toolSteps && msg.toolSteps.length > 0 && (
          <PlanTrace steps={msg.toolSteps} />
        )}

        {/* Cost badge */}
        {msg.cost && <CostBadge tokens={msg.cost.tokens} estimate={msg.cost.estimate} />}

        {/* Main response content */}
        {msg.content && (
          <div className="mt-3 text-sm text-purple-faint leading-relaxed prose-purple prose prose-sm max-w-none">
            <ReactMarkdown>{msg.content}</ReactMarkdown>
            {msg.isStreaming && (
              <span className="inline-block w-0.5 h-4 bg-purple-mid ml-0.5 animate-pulse-dot align-middle" />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
