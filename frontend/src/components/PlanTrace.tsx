import { ToolStep } from "../hooks/useSSEChat";

const STATUS: Record<string, { icon: string; color: string }> = {
  pending: { icon: "○", color: "#555" },
  running: { icon: "◌", color: "#818cf8" },
  done:    { icon: "✓", color: "#34d399" },
  error:   { icon: "✗", color: "#f87171" },
};

export function PlanTrace({ steps }: { steps: ToolStep[] }) {
  if (!steps.length) return null;
  return (
    <div style={{
      marginTop: 8, borderRadius: 12,
      background: "#1a1a1a", border: "1px solid #2a2a2a",
      padding: "10px 14px", fontSize: 12, fontFamily: "monospace",
    }}>
      <div style={{ color: "#555", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 8 }}>
        Agent Plan
      </div>
      {steps.map((s, i) => {
        const st = STATUS[s.status] ?? STATUS.pending;
        return (
          <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 6 }}>
            <span style={{ color: st.color, width: 12, textAlign: "center", fontWeight: 700 }}>{st.icon}</span>
            <span style={{ color: s.status === "done" ? "#ccc" : "#777", flex: 1 }}>{s.tool}</span>
            {s.status === "done" && s.duration_ms !== undefined && (
              <span style={{ color: "#444", marginLeft: "auto" }}>{s.duration_ms}ms</span>
            )}
          </div>
        );
      })}
    </div>
  );
}
