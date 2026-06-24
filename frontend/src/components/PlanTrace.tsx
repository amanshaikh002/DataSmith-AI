import { ToolStep } from "../hooks/useSSEChat";

const STATUS_ICON: Record<string, string> = {
  pending: "○",
  running: "◌",
  done:    "✓",
  error:   "✗",
};
const STATUS_CLASS: Record<string, string> = {
  pending: "text-muted",
  running: "text-purple-light animate-pulse-dot",
  done:    "text-emerald-400",
  error:   "text-red-400",
};

export function PlanTrace({ steps }: { steps: ToolStep[] }) {
  if (!steps.length) return null;
  return (
    <div className="mt-3 rounded-xl bg-elevated/60 border border-border/60 px-3 py-2.5 text-xs font-mono space-y-1.5">
      <div className="text-muted uppercase tracking-widest text-[10px] font-semibold mb-2">
        Agent Plan
      </div>
      {steps.map((s, i) => (
        <div key={i} className="flex items-center gap-2.5">
          <span className={`${STATUS_CLASS[s.status]} w-3 text-center font-bold`}>
            {STATUS_ICON[s.status]}
          </span>
          <span className={s.status === "done" ? "text-purple-faint" : "text-sub"}>
            {s.tool}
          </span>
          {s.status === "done" && s.duration_ms !== undefined && (
            <span className="ml-auto text-muted">{s.duration_ms}ms</span>
          )}
        </div>
      ))}
    </div>
  );
}
