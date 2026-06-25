export function CostBadge({ tokens, estimate }: { tokens: number; estimate: string }) {
  return (
    <div style={{
      display: "inline-flex", alignItems: "center", gap: 6,
      borderRadius: 20, background: "#1a1a1a", border: "1px solid #2a2a2a",
      padding: "3px 12px", fontSize: 11, color: "#666", marginTop: 8,
    }}>
      <span style={{ color: "#818cf8" }}>◈</span>
      <span>{tokens.toLocaleString()} tokens</span>
      <span style={{ color: "#444" }}>·</span>
      <span>{estimate}</span>
    </div>
  );
}
