import { useEffect, useRef } from "react";
import { Message as MsgType } from "../hooks/useSSEChat";
import { MessageBubble } from "./Message";

const MAX_W = 760;

export function ChatWindow({ messages, isLoading }: { messages: MsgType[]; isLoading: boolean }) {
  const bottomRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  /* ── Empty / hero state ── */
  if (!messages.length) {
    return (
      <div className="hero-section">
        <div className="hero-content">
          <h1 className="hero-heading">Your Move.</h1>
          <p className="hero-subtitle">Ask anything, upload files, or start building with AI.</p>
        </div>
      </div>
    );
  }

  return (
    <div style={{ flex: 1, overflowY: "auto" }}>
      <div style={{ maxWidth: MAX_W, margin: "0 auto", padding: "32px 24px 16px" }}>
        {messages.map(m => <MessageBubble key={m.id} msg={m} />)}

        {/* Thinking dots */}
        {isLoading && messages[messages.length - 1]?.role === "user" && (
          <div className="msg-in" style={{ display: "flex", gap: 14, alignItems: "center", paddingBottom: 16 }}>
            <div style={{ width: 30, flexShrink: 0 }}>
              <svg viewBox="0 0 24 24" style={{ width: 28, height: 28 }}>
                <defs>
                  <linearGradient id="tGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#7C3AED" />
                    <stop offset="100%" stopColor="#2563EB" />
                  </linearGradient>
                </defs>
                <path fill="url(#tGrad)" d="M12 2C12 2 13.8 8.5 19 10C13.8 11.5 12 18 12 18C12 18 10.2 11.5 5 10C10.2 8.5 12 2 12 2Z" />
              </svg>
            </div>
            <div><span className="dot" /><span className="dot" /><span className="dot" /></div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
