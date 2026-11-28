import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart2,
  CheckCircle2,
  Clock,
  Cpu,
  Layers,
  RefreshCw,
  ShieldAlert,
  Zap,
} from "lucide-react";

type Period = "24h" | "7d" | "30d" | "all";

interface PerformanceData {
  period: string;
  overview: {
    total_requests: number;
    success_count: number;
    partial_count: number;
    failed_count: number;
    success_rate: number | null;
    partial_failure_rate: number | null;
    avg_duration_ms: number | null;
    total_tokens: number | null;
    avg_tokens_per_request: number | null;
    rate_limit_errors: number;
  };
  latency: {
    avg_ms: number | null;
    median_ms: number | null;
    p95_ms: number | null;
    min_ms: number | null;
    max_ms: number | null;
    stages: Array<{
      stage_name: string;
      count: number;
      avg_ms: number;
      min_ms: number;
      max_ms: number;
    }>;
  };
  modalities: Array<{
    modality: string;
    count: number;
    success_count: number;
    failed_count: number;
  }>;
  workflows: {
    by_type: Array<{
      workflow_type: string;
      count: number;
      avg_duration_ms: number | null;
    }>;
    tools: Array<{
      tool_name: string;
      count: number;
      success_count: number;
      error_count: number;
      avg_duration_ms: number | null;
    }>;
  };
  token_usage: {
    requests_with_exact_tokens: number;
    requests_without_tokens: number;
    total_input_tokens: number | null;
    total_output_tokens: number | null;
    total_tokens: number | null;
    avg_input_tokens: number | null;
    avg_output_tokens: number | null;
    total_llm_calls: number;
  };
  activity: Array<{
    bucket: string;
    total: number;
    success: number;
    partial: number;
    failed: number;
  }>;
  recent_requests: Array<{
    request_id_short: string;
    timestamp: string;
    workflow_type: string;
    modality_count: number;
    modalities_used: string[];
    total_duration_ms: number | null;
    completion_status: string;
    total_tokens: number | null;
    input_tokens: number | null;
    output_tokens: number | null;
    llm_calls: number;
    rate_limit_errors: number;
  }>;
}

const API_BASE = "/api";

function fmtMs(val: number | null | undefined): string {
  if (val === null || val === undefined) return "—";
  if (val >= 1000) return `${(val / 1000).toFixed(2)}s`;
  return `${Math.round(val)}ms`;
}

function fmtNum(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return val.toLocaleString();
}

function fmtPct(val: number | null | undefined): string {
  if (val === null || val === undefined) return "—";
  return `${val.toFixed(1)}%`;
}

export function PerformancePage() {
  const [period, setPeriod] = useState<Period>("7d");
  const [data, setData] = useState<PerformanceData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchMetrics = useCallback(async (selectedPeriod: Period) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/performance?period=${selectedPeriod}&limit=25`);
      if (!res.ok) {
        const detail = await res.text();
        throw new Error(`HTTP ${res.status}: ${detail}`);
      }
      const json: PerformanceData = await res.json();
      setData(json);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load telemetry");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMetrics(period);
  }, [period, fetchMetrics]);

  const maxActivityTotal = data?.activity.length
    ? Math.max(...data.activity.map((b) => b.total), 1)
    : 1;

  const maxStageAvg = data?.latency.stages.length
    ? Math.max(...data.latency.stages.map((s) => s.avg_ms), 1)
    : 1;

  const maxModCount = data?.modalities.length
    ? Math.max(...data.modalities.map((m) => m.count), 1)
    : 1;

  return (
    <div className="h-full overflow-y-auto p-4 md:p-8 custom-scrollbar">
      <div className="max-w-6xl mx-auto space-y-6 animate-[fadeIn_0.3s_ease-out]">
        {/* Header + Controls */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-infera-textPrimary flex items-center gap-2.5">
              <BarChart2 className="text-infera-accent2" size={26} />
              AI Performance & Telemetry
            </h1>
            <p className="text-sm text-infera-textSecondary mt-1">
              Real-time execution latency, modality reliability, and provider token analytics backed by SQLite.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center bg-infera-card border border-infera-border rounded-lg p-1">
              {(["24h", "7d", "30d", "all"] as Period[]).map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                    period === p
                      ? "bg-infera-accent1 text-white"
                      : "text-infera-textSecondary hover:text-infera-textPrimary"
                  }`}
                >
                  {p === "all" ? "All" : p.toUpperCase()}
                </button>
              ))}
            </div>
            <button
              onClick={() => fetchMetrics(period)}
              disabled={loading}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-infera-card border border-infera-border text-xs font-medium text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-cardHover transition-colors disabled:opacity-50"
              title="Refresh telemetry"
            >
              <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
              Refresh
            </button>
          </div>
        </div>

        {/* Error State */}
        {error && (
          <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm flex items-center gap-2.5">
            <AlertTriangle size={18} className="shrink-0" />
            <span>Failed to load telemetry: {error}</span>
          </div>
        )}

        {/* Loading State */}
        {loading && !data && (
          <div className="premium-card p-12 text-center text-infera-textSecondary text-sm">
            Loading telemetry metrics...
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && data && data.overview.total_requests === 0 && (
          <div className="premium-card p-12 text-center space-y-3">
            <div className="w-12 h-12 rounded-xl bg-infera-accent1/10 border border-infera-accent1/20 flex items-center justify-center mx-auto text-infera-accent2">
              <Activity size={24} />
            </div>
            <h2 className="text-lg font-medium text-infera-textPrimary">No telemetry recorded yet</h2>
            <p className="text-sm text-infera-textSecondary max-w-md mx-auto">
              Send a chat message or upload a PDF, image, or audio file in the Chat workspace. Real execution timings,
              modality outcomes, and token usage will appear here automatically.
            </p>
          </div>
        )}

        {/* Populated Dashboard */}
        {data && data.overview.total_requests > 0 && (
          <>
            {/* Overview Cards (7 metrics) */}
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
              <MetricCard
                icon={<Activity size={16} className="text-infera-accent2" />}
                label="Total Requests"
                value={fmtNum(data.overview.total_requests)}
              />
              <MetricCard
                icon={<CheckCircle2 size={16} className="text-emerald-400" />}
                label="Success Rate"
                value={fmtPct(data.overview.success_rate)}
                sub={`${data.overview.success_count} ok`}
              />
              <MetricCard
                icon={<Clock size={16} className="text-blue-400" />}
                label="Avg Latency"
                value={fmtMs(data.overview.avg_duration_ms)}
                sub={`p95: ${fmtMs(data.latency.p95_ms)}`}
              />
              <MetricCard
                icon={<Cpu size={16} className="text-purple-400" />}
                label="Exact Tokens"
                value={fmtNum(data.overview.total_tokens)}
                sub={`${data.token_usage.requests_with_exact_tokens} exact`}
              />
              <MetricCard
                icon={<Zap size={16} className="text-indigo-400" />}
                label="Avg Tokens/Req"
                value={fmtNum(
                  data.overview.avg_tokens_per_request !== null
                    ? Math.round(data.overview.avg_tokens_per_request)
                    : null
                )}
              />
              <MetricCard
                icon={<Layers size={16} className="text-amber-400" />}
                label="Partial Failures"
                value={fmtPct(data.overview.partial_failure_rate)}
                sub={`${data.overview.partial_count} partial`}
              />
              <MetricCard
                icon={<ShieldAlert size={16} className="text-rose-400" />}
                label="Rate Limits (429)"
                value={fmtNum(data.overview.rate_limit_errors)}
                sub={`${data.overview.failed_count} failed`}
              />
            </div>

            {/* Activity Chart + Token Breakdown */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {/* Activity SVG Bar Chart */}
              <div className="premium-card p-5 lg:col-span-2">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-sm font-semibold text-infera-textPrimary">Request Activity</h2>
                  <div className="flex items-center gap-3 text-[11px] text-infera-textSecondary">
                    <span className="flex items-center gap-1">
                      <span className="w-2.5 h-2.5 rounded-sm bg-emerald-500/80 inline-block" /> Success
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="w-2.5 h-2.5 rounded-sm bg-amber-500/80 inline-block" /> Partial
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="w-2.5 h-2.5 rounded-sm bg-rose-500/80 inline-block" /> Failed
                    </span>
                  </div>
                </div>

                {data.activity.length === 0 ? (
                  <p className="text-xs text-infera-textSecondary py-8 text-center">No activity buckets in range.</p>
                ) : (
                  <div className="w-full overflow-x-auto">
                    <svg
                      viewBox={`0 0 ${Math.max(data.activity.length * 44, 320)} 170`}
                      className="w-full h-44"
                      role="img"
                      aria-label="Request activity bar chart"
                    >
                      {data.activity.map((b, idx) => {
                        const barW = 24;
                        const x = idx * 44 + 14;
                        const maxH = 120;
                        const hSuccess = (b.success / maxActivityTotal) * maxH;
                        const hPartial = (b.partial / maxActivityTotal) * maxH;
                        const hFailed = (b.failed / maxActivityTotal) * maxH;
                        const ySuccess = 135 - hSuccess;
                        const yPartial = ySuccess - hPartial;
                        const yFailed = yPartial - hFailed;
                        const shortLabel = b.bucket.length > 10 ? b.bucket.slice(11) : b.bucket.slice(5);

                        return (
                          <g key={b.bucket}>
                            <title>{`${b.bucket}: ${b.total} total (${b.success} ok, ${b.partial} partial, ${b.failed} failed)`}</title>
                            {hSuccess > 0 && (
                              <rect x={x} y={ySuccess} width={barW} height={hSuccess} rx={2} fill="rgba(16,185,129,0.8)" />
                            )}
                            {hPartial > 0 && (
                              <rect x={x} y={yPartial} width={barW} height={hPartial} rx={2} fill="rgba(245,158,11,0.85)" />
                            )}
                            {hFailed > 0 && (
                              <rect x={x} y={yFailed} width={barW} height={hFailed} rx={2} fill="rgba(244,63,94,0.85)" />
                            )}
                            <text
                              x={x + barW / 2}
                              y={155}
                              textAnchor="middle"
                              className="fill-infera-textSecondary text-[9px]"
                            >
                              {shortLabel}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  </div>
                )}
              </div>

              {/* Token Analytics */}
              <div className="premium-card p-5 space-y-4">
                <h2 className="text-sm font-semibold text-infera-textPrimary">Provider Token Usage</h2>
                <div className="space-y-2.5 text-xs">
                  <Row label="Total LLM Calls" value={fmtNum(data.token_usage.total_llm_calls)} />
                  <Row label="Requests w/ Exact Tokens" value={fmtNum(data.token_usage.requests_with_exact_tokens)} />
                  <Row label="Requests w/o Token Metadata" value={fmtNum(data.token_usage.requests_without_tokens)} />
                  <div className="border-t border-infera-border pt-2.5 space-y-2">
                    <Row label="Input Tokens" value={fmtNum(data.token_usage.total_input_tokens)} />
                    <Row label="Output Tokens" value={fmtNum(data.token_usage.total_output_tokens)} />
                    <Row label="Total Exact Tokens" value={fmtNum(data.token_usage.total_tokens)} highlight />
                    <Row
                      label="Avg Input / Output"
                      value={
                        data.token_usage.avg_input_tokens !== null && data.token_usage.avg_output_tokens !== null
                          ? `${Math.round(data.token_usage.avg_input_tokens)} / ${Math.round(data.token_usage.avg_output_tokens)}`
                          : "N/A"
                      }
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* Stage Latency + Modality Distribution */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {/* Stage Latency */}
              <div className="premium-card p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-infera-textPrimary">Execution Stage Latency</h2>
                  <span className="text-[11px] text-infera-textSecondary">
                    Median: {fmtMs(data.latency.median_ms)} · Max: {fmtMs(data.latency.max_ms)}
                  </span>
                </div>
                <div className="space-y-3">
                  {data.latency.stages.map((s) => (
                    <div key={s.stage_name} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="text-infera-textPrimary font-mono">{s.stage_name}</span>
                        <span className="text-infera-textSecondary">
                          avg {fmtMs(s.avg_ms)} · max {fmtMs(s.max_ms)} ({s.count}x)
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-infera-bg2 overflow-hidden">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-infera-accent1 to-infera-accent3"
                          style={{ width: `${Math.max(4, (s.avg_ms / maxStageAvg) * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Modality Distribution + Workflows */}
              <div className="premium-card p-5 space-y-5">
                <div>
                  <h2 className="text-sm font-semibold text-infera-textPrimary mb-3">Modality Usage & Reliability</h2>
                  <div className="space-y-2.5">
                    {data.modalities.map((m) => (
                      <div key={m.modality} className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="text-infera-textPrimary capitalize">{m.modality}</span>
                          <span className="text-infera-textSecondary">
                            {m.count} total ({m.success_count} ok, {m.failed_count} failed)
                          </span>
                        </div>
                        <div className="h-2 rounded-full bg-infera-bg2 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-emerald-500/80"
                            style={{ width: `${Math.max(4, (m.count / maxModCount) * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="border-t border-infera-border pt-4">
                  <h3 className="text-xs font-semibold text-infera-textSecondary uppercase tracking-wider mb-2.5">
                    Workflows & Tools
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {data.workflows.by_type.map((w) => (
                      <span
                        key={w.workflow_type}
                        className="px-2.5 py-1 rounded-lg bg-infera-bg2 border border-infera-border text-xs text-infera-textPrimary"
                      >
                        {w.workflow_type}: <strong>{w.count}</strong> ({fmtMs(w.avg_duration_ms)})
                      </span>
                    ))}
                    {data.workflows.tools.map((t) => (
                      <span
                        key={t.tool_name}
                        className="px-2.5 py-1 rounded-lg bg-infera-accent1/10 border border-infera-accent1/20 text-xs text-infera-accent3"
                      >
                        {t.tool_name}: {t.count}x ({fmtMs(t.avg_duration_ms)})
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Recent Requests Table (privacy-safe: no prompts, no filenames) */}
            <div className="premium-card p-5">
              <h2 className="text-sm font-semibold text-infera-textPrimary mb-3">Recent Requests</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-infera-border text-infera-textSecondary">
                      <th className="py-2 pr-3 font-medium">ID</th>
                      <th className="py-2 pr-3 font-medium">Timestamp</th>
                      <th className="py-2 pr-3 font-medium">Workflow</th>
                      <th className="py-2 pr-3 font-medium">Modalities</th>
                      <th className="py-2 pr-3 font-medium">Duration</th>
                      <th className="py-2 pr-3 font-medium">LLM Calls</th>
                      <th className="py-2 pr-3 font-medium">Tokens</th>
                      <th className="py-2 font-medium">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-infera-border/60">
                    {data.recent_requests.map((r) => (
                      <tr key={r.request_id_short + r.timestamp} className="hover:bg-infera-bg2/50">
                        <td className="py-2.5 pr-3 font-mono text-infera-textSecondary">{r.request_id_short}</td>
                        <td className="py-2.5 pr-3 text-infera-textSecondary">
                          {new Date(r.timestamp).toLocaleString()}
                        </td>
                        <td className="py-2.5 pr-3 text-infera-textPrimary">{r.workflow_type}</td>
                        <td className="py-2.5 pr-3 text-infera-textSecondary">
                          {r.modalities_used.join(", ") || "text"} ({r.modality_count})
                        </td>
                        <td className="py-2.5 pr-3 text-infera-textPrimary">{fmtMs(r.total_duration_ms)}</td>
                        <td className="py-2.5 pr-3 text-infera-textSecondary">{r.llm_calls}</td>
                        <td className="py-2.5 pr-3 text-infera-textPrimary">{fmtNum(r.total_tokens)}</td>
                        <td className="py-2.5">
                          <StatusBadge status={r.completion_status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

function MetricCard({
  icon,
  label,
  value,
  sub,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  sub?: string;
}) {
  return (
    <div className="premium-card p-3.5 space-y-1.5">
      <div className="flex items-center justify-between text-infera-textSecondary text-[11px]">
        <span>{label}</span>
        {icon}
      </div>
      <div className="text-lg font-semibold text-infera-textPrimary">{value}</div>
      {sub && <div className="text-[11px] text-infera-textSecondary">{sub}</div>}
    </div>
  );
}

function Row({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-infera-textSecondary">{label}</span>
      <span className={highlight ? "font-semibold text-infera-accent3" : "text-infera-textPrimary"}>{value}</span>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const styles =
    status === "success"
      ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
      : status === "partial"
        ? "bg-amber-500/15 text-amber-300 border-amber-500/30"
        : "bg-rose-500/15 text-rose-300 border-rose-500/30";
  return <span className={`px-2 py-0.5 rounded-full border text-[11px] font-medium ${styles}`}>{status}</span>;
}
