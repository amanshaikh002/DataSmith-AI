import ReactMarkdown from "react-markdown";
import { Message as MsgType } from "../hooks/useSSEChat";
import { ExtractedPanel } from "./ExtractedPanel";
import { PlanTrace } from "./PlanTrace";
import { CostBadge } from "./CostBadge";

const FILE_ICON: Record<string, string> = {
  pdf: "📄",
  mp3: "🎵",
  wav: "🎵",
  m4a: "🎵",
  jpg: "🖼️",
  jpeg: "🖼️",
  png: "🖼️",
  gif: "🖼️",
};
function fileIcon(name: string) {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  return FILE_ICON[ext] ?? "📎";
}

export function MessageBubble({ msg }: { msg: MsgType }) {
  const isUser = msg.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[75%] rounded-2xl rounded-tr-sm bg-blue-600 text-white px-4 py-3 text-sm">
          {msg.content && <p>{msg.content}</p>}
          {msg.files && msg.files.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {msg.files.map((f, i) => (
                <span key={i} className="inline-flex items-center gap-1 rounded-full bg-blue-500/60 px-2 py-0.5 text-xs">
                  {fileIcon(f)} {f}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[85%] w-full">
        <div className="flex items-center gap-2 mb-1.5">
          <span className="text-blue-400 font-bold text-sm">◆ Data-Smith AI</span>
          {msg.isStreaming && (
            <span className="inline-block h-2 w-2 rounded-full bg-blue-400 animate-pulse" />
          )}
          {msg.isFollowup && (
            <span className="text-xs text-yellow-400 bg-yellow-400/10 rounded-full px-2 py-0.5">needs clarification</span>
          )}
        </div>

        {/* Extracted text panel */}
        {msg.extractedTexts && msg.extractedTexts.length > 0 && (
          <ExtractedPanel entries={msg.extractedTexts} />
        )}

        {/* Plan trace */}
        {msg.toolSteps && msg.toolSteps.length > 0 && (
          <PlanTrace steps={msg.toolSteps} />
        )}

        {/* Cost badge */}
        {msg.cost && <CostBadge tokens={msg.cost.tokens} estimate={msg.cost.estimate} />}

        {/* Main response */}
        {msg.content && (
          <div className="mt-3 rounded-2xl rounded-tl-sm bg-gray-800 px-4 py-3 text-sm text-gray-100 prose prose-invert prose-sm max-w-none">
            <ReactMarkdown>{msg.content}</ReactMarkdown>
            {msg.isStreaming && <span className="inline-block ml-0.5 animate-pulse">▋</span>}
          </div>
        )}
      </div>
    </div>
  );
}
