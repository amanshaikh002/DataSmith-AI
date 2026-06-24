export function CostBadge({ tokens, estimate }: { tokens: number; estimate: string }) {
  return (
    <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-gray-800 border border-gray-700 px-2.5 py-0.5 text-xs text-gray-400">
      <span>💰</span>
      <span>~{tokens.toLocaleString()} tokens</span>
      <span className="text-gray-600">·</span>
      <span>{estimate}</span>
    </div>
  );
}
