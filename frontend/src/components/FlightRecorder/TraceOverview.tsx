import { useState, useEffect } from "react";
import {
  TrendingUp,
  CheckCircle,
  AlertCircle,
  Clock,
  Zap,
  ArrowRight,
} from "lucide-react";
import { fetchTraces, TraceSummary } from "../../api/traces";
import {
  calculateAverageDuration,
  calculateSuccessRate,
  formatDuration,
  formatRelativeTime,
} from "../../utils/traces";

interface TraceOverviewProps {
  installationId: string;
  onExploreTraces: () => void;
}

export function TraceOverview({ installationId, onExploreTraces }: TraceOverviewProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [traces, setTraces] = useState<TraceSummary[]>([]);

  useEffect(() => {
    loadTraces();
  }, [installationId]);

  async function loadTraces() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchTraces(installationId, { limit: 100, offset: 0 });
      if (response.status === "ok") {
        setTraces(response.data);
      } else {
        setError(response.error || "Failed to load traces");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load traces");
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="h-24 bg-infera-card border border-infera-border rounded-lg animate-pulse" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-red-400 text-sm">
        {error}
        <button
          onClick={loadTraces}
          className="ml-4 px-3 py-1 bg-red-500/20 hover:bg-red-500/30 rounded text-xs font-medium transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  if (traces.length === 0) {
    return (
      <div className="text-center py-12 bg-infera-card/50 border border-infera-border rounded-lg">
        <Zap size={32} className="mx-auto text-infera-textSecondary mb-3" />
        <p className="text-infera-textSecondary mb-4">No traces recorded yet.</p>
        <p className="text-infera-textSecondary text-sm mb-6">
          Start a conversation to begin recording execution traces.
        </p>
      </div>
    );
  }

  const totalTraces = traces.length;
  const successfulTraces = traces.filter((t) => t.execution_status === "success").length;
  const failedTraces = traces.filter((t) => t.execution_status === "failure").length;
  const durations = traces.map((t) => t.total_duration_ms).filter((d) => d != null) as number[];
  const avgDuration = calculateAverageDuration(durations);
  const successRate = calculateSuccessRate(traces.map((t) => t.execution_status));
  const totalTokens = traces.reduce((sum, t) => sum + (t.total_tokens || 0), 0);
  const recentTraces = traces.slice(0, 5);

  const stats = [
    {
      icon: <TrendingUp size={20} />,
      label: "Total Traces",
      value: totalTraces,
      color: "text-blue-400",
    },
    {
      icon: <CheckCircle size={20} />,
      label: "Successful",
      value: successfulTraces,
      color: "text-emerald-400",
    },
    {
      icon: <AlertCircle size={20} />,
      label: "Failed",
      value: failedTraces,
      color: "text-red-400",
    },
    {
      icon: <Clock size={20} />,
      label: "Avg Duration",
      value: formatDuration(avgDuration),
      color: "text-amber-400",
    },
    {
      icon: <Zap size={20} />,
      label: "Total Tokens",
      value: totalTokens > 0 ? (totalTokens / 1000).toFixed(1) + "K" : "—",
      color: "text-purple-400",
    },
    {
      icon: <TrendingUp size={20} />,
      label: "Success Rate",
      value: successRate.toFixed(0) + "%",
      color: "text-infera-accent2",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {stats.map((stat, i) => (
          <div
            key={i}
            className="bg-infera-card border border-infera-border rounded-lg p-4 hover:bg-infera-cardHover transition-colors"
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-infera-textSecondary text-xs font-medium uppercase tracking-wide mb-1">
                  {stat.label}
                </p>
                <p className={`text-2xl font-semibold ${stat.color}`}>{stat.value}</p>
              </div>
              <div className={`${stat.color} opacity-20`}>{stat.icon}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Traces */}
      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-infera-textPrimary">Recent Executions</h2>
        <div className="bg-infera-card border border-infera-border rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead className="border-b border-infera-border">
              <tr>
                <th className="text-left p-3 text-infera-textSecondary font-medium">Status</th>
                <th className="text-left p-3 text-infera-textSecondary font-medium">Query</th>
                <th className="text-left p-3 text-infera-textSecondary font-medium">Duration</th>
                <th className="text-left p-3 text-infera-textSecondary font-medium">When</th>
                <th className="text-left p-3 text-infera-textSecondary font-medium">Tokens</th>
              </tr>
            </thead>
            <tbody>
              {recentTraces.map((trace) => (
                <tr key={trace.trace_id} className="border-b border-infera-border hover:bg-infera-cardHover transition-colors">
                  <td className="p-3">
                    <span
                      className={`px-2 py-1 rounded text-xs font-medium ${
                        trace.execution_status === "success"
                          ? "bg-emerald-500/10 text-emerald-400"
                          : trace.execution_status === "failure"
                          ? "bg-red-500/10 text-red-400"
                          : "bg-yellow-500/10 text-yellow-400"
                      }`}
                    >
                      {trace.execution_status}
                    </span>
                  </td>
                  <td className="p-3 text-infera-textPrimary truncate">
                    {trace.query_summary || "—"}
                  </td>
                  <td className="p-3 text-infera-textSecondary">
                    {formatDuration(trace.total_duration_ms)}
                  </td>
                  <td className="p-3 text-infera-textSecondary">
                    {formatRelativeTime(trace.start_time)}
                  </td>
                  <td className="p-3 text-infera-textSecondary">
                    {trace.total_tokens || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Explore Button */}
        <button
          onClick={onExploreTraces}
          className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-infera-accent2/10 hover:bg-infera-accent2/20 text-infera-accent2 font-medium rounded-lg transition-colors border border-infera-accent2/30"
        >
          Explore All Traces
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
