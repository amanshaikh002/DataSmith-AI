import { useEffect, useRef } from "react";
import { Message as MsgType } from "../hooks/useSSEChat";
import { MessageBubble } from "./Message";

export function ChatWindow({ messages }: { messages: MsgType[] }) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (!messages.length) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center px-6 select-none">
        <div className="text-5xl mb-4">◆</div>
        <h2 className="text-2xl font-semibold text-gray-200 mb-2">Data-Smith AI</h2>
        <p className="text-gray-500 text-sm max-w-sm">
          Upload images, PDFs, or audio files and ask anything. I'll extract, reason, and respond.
        </p>
        <div className="mt-6 grid grid-cols-2 gap-2 text-xs text-gray-500 max-w-sm w-full">
          {[
            "Summarize this PDF",
            "Explain the code in this screenshot",
            "Transcribe and summarize this audio",
            "Find the YouTube link in this PDF and summarize it",
          ].map((ex) => (
            <div key={ex} className="rounded-xl border border-gray-700 bg-gray-800/50 px-3 py-2 text-gray-400">
              {ex}
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      {messages.map((m) => (
        <MessageBubble key={m.id} msg={m} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
