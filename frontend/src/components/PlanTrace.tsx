import { ToolStep } from "../hooks/useSSEChat";

const statusIcon: Record<string, string> = {
  pending: "○",
  running: "⟳",
  done: "✓",
  error: "✗",
};
const statusColor: Record<string, string> = {
  pending: "text-gray-500",
  running: "text-blue-400 animate-spin-slow",
  done: "text-green-400",
  error: "text-red-400",
};

export function PlanTrace({ steps }: { steps: ToolStep[] }) {
  if (!steps.length) return null;
  return (
    <div className="mt-3 rounded-lg bg-gray-800/60 border border-gray-700 px-3 py-2 text-xs font-mono space-y-1">
      <div className="text-gray-400 font-semibold mb-1 text-[11px] uppercase tracking-wider">Plan Trace</div>
      {steps.map((s, i) => (
        <div key={i} className="flex items-center gap-2">
          <span className={`${statusColor[s.status]} font-bold`}>{statusIcon[s.status]}</span>
          <span className="text-gray-300">{s.tool}</span>
          {s.duration_ms !== undefined && s.status === "done" && (
            <span className="text-gray-500 ml-auto">{s.duration_ms}ms</span>
          )}
        </div>
      ))}
    </div>
  );
}
