import { useState, useEffect } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { fetchTraces, TraceSummary } from "../../api/traces";
import {
  formatRelativeTime,
  formatDuration,
  shortenTraceId,
  getStatusColor,
} from "../../utils/traces";

interface TraceExplorerProps {
  installationId: string;
  conversationFilter?: string;
  onConversationFilterChange: (id: string | undefined) => void;
  onTraceSelect: (trace: TraceSummary) => void;
}

export function TraceExplorer({
  installationId,
  conversationFilter,
  onConversationFilterChange,
  onTraceSelect,
}: TraceExplorerProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [traces, setTraces] = useState<TraceSummary[]>([]);
  const [offset, setOffset] = useState(0);
  const limit = 20;

  useEffect(() => {
    loadTraces();
  }, [installationId, conversationFilter, offset]);

  async function loadTraces() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchTraces(installationId, {
        conversationId: conversationFilter,
        limit,
        offset,
      });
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
      <div className="space-y-3">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="h-16 bg-infera-card border border-infera-border rounded-lg animate-pulse"
          />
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
        <p className="text-infera-textSecondary">No traces found</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Trace List */}
      <div className="space-y-2">
        {traces.map((trace) => (
          <button
            key={trace.trace_id}
            onClick={() => onTraceSelect(trace)}
            className="w-full text-left bg-infera-card border border-infera-border rounded-lg p-4 hover:bg-infera-cardHover transition-colors group"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-2">
                  <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(trace.execution_status)}`}>
                    {trace.execution_status}
                  </span>
                  <span className="text-xs text-infera-textSecondary font-mono">
                    {shortenTraceId(trace.trace_id)}
                  </span>
                </div>
                <p className="text-infera-textPrimary truncate text-sm">
                  {trace.query_summary || "Query"}
                </p>
              </div>
              <div className="text-right flex-shrink-0">
                <p className="text-xs text-infera-textSecondary whitespace-nowrap">
                  {formatRelativeTime(trace.start_time)}
                </p>
                <p className="text-xs text-infera-textSecondary">
                  {formatDuration(trace.total_duration_ms)}
                </p>
              </div>
            </div>
          </button>
        ))}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between pt-4">
        <button
          onClick={() => setOffset(Math.max(0, offset - limit))}
          disabled={offset === 0}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-infera-card border border-infera-border hover:bg-infera-cardHover disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <ChevronLeft size={16} />
          Previous
        </button>
        <span className="text-infera-textSecondary text-sm">
          {offset + 1} - {offset + traces.length}
        </span>
        <button
          onClick={() => setOffset(offset + limit)}
          disabled={traces.length < limit}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-infera-card border border-infera-border hover:bg-infera-cardHover disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Next
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}
