import { useEffect, useRef } from "react";
import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { useSSEChat } from "./hooks/useSSEChat";

// Particles generated once — each has independent float + twinkle timing
const PARTICLES = Array.from({ length: 26 }, (_, i) => ({
  id: i,
  left:            `${Math.random() * 100}%`,
  top:             `${Math.random() * 100}%`,
  size:            Math.random() * 1.8 + 0.6,
  op:              Math.random() * 0.2 + 0.04,
  floatDuration:   `${Math.random() * 28 + 18}s`,
  floatDelay:      `${-(Math.random() * 30)}s`,
  twinkleDuration: `${Math.random() * 3.5 + 2}s`,
  twinkleDelay:    `${-(Math.random() * 4)}s`,
}));

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();
  const isEmpty = messages.length === 0;
  const mouseGlowRef = useRef<HTMLDivElement>(null);

  // Cursor-following ambient light — slight delay for a natural feel
  useEffect(() => {
    let rafId: number;
    const el = mouseGlowRef.current;
    const onMove = (e: MouseEvent) => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        if (el) {
          el.style.background = `radial-gradient(480px circle at ${e.clientX}px ${e.clientY}px, rgba(110,80,200,0.05) 0%, transparent 70%)`;
        }
      });
    };
    window.addEventListener("mousemove", onMove);
    return () => { window.removeEventListener("mousemove", onMove); cancelAnimationFrame(rafId); };
  }, []);

  return (
    <div className="app-root">
      {/* Layered central glow — blue / indigo / purple blend */}
      <div className="center-glow" />

      {/* Twinkling deep-space particles */}
      {PARTICLES.map(p => (
        <div
          key={p.id}
          className="particle"
          style={{
            "--op": p.op,
            left: p.left,
            top:  p.top,
            width:  p.size,
            height: p.size,
            animationDuration: `${p.floatDuration}, ${p.twinkleDuration}`,
            animationDelay:    `${p.floatDelay}, ${p.twinkleDelay}`,
          } as React.CSSProperties}
        />
      ))}

      {/* Cursor ambient light */}
      <div ref={mouseGlowRef} className="mouse-glow" />

      <div className="app-layout">
        <ChatWindow messages={messages} isLoading={isLoading} />
        <InputArea onSubmit={submit} disabled={isLoading} isEmpty={isEmpty} />
      </div>
    </div>
  );
}
