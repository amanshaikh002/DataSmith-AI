import { useEffect, useRef } from "react";
import { Message as MsgType } from "../hooks/useSSEChat";
import { MessageBubble } from "./Message";

const EXAMPLES = [
  "Summarize this PDF document",
  "Explain the code in this screenshot",
  "Transcribe and summarize this lecture audio",
  "Find the YouTube link in this PDF and summarize it",
];

export function ChatWindow({ messages }: { messages: MsgType[] }) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (!messages.length) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center px-6 select-none relative z-10">
        <h1 className="text-3xl font-light text-purple-faint mb-1 tracking-tight">
          What should we focus on?
        </h1>
        <p className="text-sub text-sm mb-10">
          Upload images, PDFs, or audio — I'll extract, reason, and respond.
        </p>

        {/* Example chips */}
        <div className="grid grid-cols-2 gap-2 max-w-lg w-full">
          {EXAMPLES.map((ex) => (
            <div
              key={ex}
              className="rounded-xl border border-border bg-surface/60 px-4 py-3 text-xs text-sub hover:text-purple-light hover:border-purple-mid/40 hover:bg-elevated/60 cursor-pointer transition-all duration-150 text-left"
            >
              {ex}
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6 relative z-10">
      {messages.map((m) => (
        <MessageBubble key={m.id} msg={m} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
