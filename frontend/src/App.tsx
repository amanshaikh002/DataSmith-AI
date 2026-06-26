import { useEffect, useRef } from "react";
import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { useSSEChat } from "./hooks/useSSEChat";

// Very sparse, faint particles for depth — stable across re-renders
const PARTICLES = Array.from({ length: 22 }, (_, i) => ({
  id: i,
  left: `${Math.random() * 100}%`,
  top:  `${Math.random() * 100}%`,
  size: Math.random() * 1.8 + 0.6,
  opacity: Math.random() * 0.18 + 0.04,
  duration: `${Math.random() * 28 + 18}s`,
  delay:    `${-(Math.random() * 30)}s`,
}));

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();
  const isEmpty = messages.length === 0;
  const mouseGlowRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let rafId: number;
    const el = mouseGlowRef.current;
    const onMove = (e: MouseEvent) => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        if (el) {
          el.style.background = `radial-gradient(500px circle at ${e.clientX}px ${e.clientY}px, rgba(60,100,220,0.04) 0%, transparent 70%)`;
        }
      });
    };
    window.addEventListener("mousemove", onMove);
    return () => { window.removeEventListener("mousemove", onMove); cancelAnimationFrame(rafId); };
  }, []);

  return (
    <div className="app-root">
      {/* Central Gemini-style blue radial glow */}
      <div className="center-glow" />

      {/* Subtle deep-space particles */}
      {PARTICLES.map(p => (
        <div
          key={p.id}
          className="particle"
          style={{
            left: p.left, top: p.top,
            width: p.size, height: p.size,
            opacity: p.opacity,
            animationDuration: p.duration,
            animationDelay:    p.delay,
          }}
        />
      ))}

      {/* Mouse-following glow */}
      <div ref={mouseGlowRef} className="mouse-glow" />

      {/* Main app layout */}
      <div className="app-layout">
        <ChatWindow messages={messages} isLoading={isLoading} />
        <InputArea onSubmit={submit} disabled={isLoading} isEmpty={isEmpty} />
      </div>
    </div>
  );
}
