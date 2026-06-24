export function CostBadge({ tokens, estimate }: { tokens: number; estimate: string }) {
  return (
    <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-elevated border border-border/60 px-3 py-1 text-[11px] text-sub">
      <span className="text-purple-light">◈</span>
      <span>{tokens.toLocaleString()} tokens</span>
      <span className="text-muted">·</span>
      <span>{estimate}</span>
    </div>
  );
}
