import { useState, useEffect } from "react";
import { ArrowLeft } from "lucide-react";
import { fetchTraceDetails, TraceSummary } from "../../api/traces";
import { formatDuration, formatRelativeTime } from "../../utils/traces";
import { ExecutionTimeline } from "./ExecutionTimeline";

interface TraceDetailViewProps {
  trace: TraceSummary;
  installationId: string;
  onBack: () => void;
}

export function TraceDetailView({
  trace,
  installationId,
  onBack,
}: TraceDetailViewProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [details, setDetails] = useState<any>(null);

  useEffect(() => {
    loadDetails();
  }, [trace.trace_id]);

  async function loadDetails() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchTraceDetails(trace.trace_id, installationId);
      if (response.status === "ok") {
        setDetails(response.data);
      } else {
        setError(response.error || "Failed to load trace details");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load trace details");
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-16 bg-infera-card border border-infera-border rounded-lg animate-pulse" />
        <div className="h-96 bg-infera-card border border-infera-border rounded-lg animate-pulse" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4 text-red-400 text-sm">
        {error}
        <button
          onClick={loadDetails}
          className="ml-4 px-3 py-1 bg-red-500/20 hover:bg-red-500/30 rounded text-xs font-medium transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!details) {
    return <div className="text-infera-textSecondary">No trace details available</div>;
  }

  return (
    <div className="space-y-6">
      {/* Back Button */}
      <button
        onClick={onBack}
        className="flex items-center gap-2 text-infera-accent2 hover:text-infera-accent3 transition-colors mb-4"
      >
        <ArrowLeft size={16} />
        Back to History
      </button>

      {/* Metadata Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {[
          { label: "Status", value: details.execution_status },
          { label: "Duration", value: formatDuration(details.total_duration_ms) },
          { label: "Started", value: formatRelativeTime(details.start_time) },
          { label: "Nodes", value: details.node_count || "—" },
          { label: "LLM Calls", value: details.llm_call_count || "—" },
          { label: "Total Tokens", value: details.total_tokens || "—" },
        ].map((item, i) => (
          <div
            key={i}
            className="bg-infera-card border border-infera-border rounded-lg p-4"
          >
            <p className="text-xs text-infera-textSecondary font-medium uppercase tracking-wide mb-1">
              {item.label}
            </p>
            <p className="text-lg font-semibold text-infera-textPrimary">
              {item.value}
            </p>
          </div>
        ))}
      </div>

      {/* Events Timeline */}
      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-infera-textPrimary">Execution Timeline</h2>
        <ExecutionTimeline
          traceId={trace.trace_id}
          installationId={installationId}
        />
      </div>
    </div>
  );
}
