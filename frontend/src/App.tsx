import { useEffect, useRef } from "react";
import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { useSSEChat } from "./hooks/useSSEChat";

// Generated once at module load — stable across re-renders
const PARTICLES = Array.from({ length: 42 }, (_, i) => ({
  id: i,
  left: `${Math.random() * 100}%`,
  top:  `${Math.random() * 100}%`,
  size: Math.random() * 2.2 + 0.8,
  opacity: Math.random() * 0.32 + 0.05,
  duration: `${Math.random() * 22 + 14}s`,
  delay:    `${-(Math.random() * 25)}s`,
}));

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();
  const isEmpty = messages.length === 0;
  const mouseGlowRef = useRef<HTMLDivElement>(null);

  // Cursor-following radial glow — RAF-throttled for 60fps
  useEffect(() => {
    let rafId: number;
    const el = mouseGlowRef.current;
    const onMove = (e: MouseEvent) => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        if (el) {
          el.style.background = `radial-gradient(700px circle at ${e.clientX}px ${e.clientY}px, rgba(139,92,246,0.055) 0%, transparent 70%)`;
        }
      });
    };
    window.addEventListener("mousemove", onMove);
    return () => { window.removeEventListener("mousemove", onMove); cancelAnimationFrame(rafId); };
  }, []);

  return (
    <div className="app-root">
      {/* Animated gradient mesh */}
      <div className="bg-mesh" />

      {/* Aurora blobs */}
      <div className="aurora-blob aurora-1" />
      <div className="aurora-blob aurora-2" />
      <div className="aurora-blob aurora-3" />
      <div className="aurora-blob aurora-4" />

      {/* Deep-space particles */}
      {PARTICLES.map(p => (
        <div
          key={p.id}
          className="particle"
          style={{
            left: p.left,
            top:  p.top,
            width:  p.size,
            height: p.size,
            opacity: p.opacity,
            animationDuration: p.duration,
            animationDelay:    p.delay,
          }}
        />
      ))}

      {/* Mouse-following glow */}
      <div ref={mouseGlowRef} className="mouse-glow" />

      {/* Main app */}
      <div className="app-layout">
        {isEmpty && <div className="hero-glow" />}
        <ChatWindow messages={messages} isLoading={isLoading} />
        <InputArea onSubmit={submit} disabled={isLoading} isEmpty={isEmpty} />
      </div>
    </div>
  );
}
