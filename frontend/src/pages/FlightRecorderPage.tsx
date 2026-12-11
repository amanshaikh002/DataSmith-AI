import { useState } from "react";
import { Activity } from "lucide-react";
import { useInstallationId } from "../hooks/useInstallationId";
import { TraceOverview } from "../components/FlightRecorder/TraceOverview";
import { TraceExplorer } from "../components/FlightRecorder/TraceExplorer";
import { TraceDetailView } from "../components/FlightRecorder/TraceDetailView";
import type { TraceSummary } from "../api/traces";

type ViewMode = "overview" | "explorer" | "details";

export function FlightRecorderPage() {
  const installationId = useInstallationId();
  const [viewMode, setViewMode] = useState<ViewMode>("overview");
  const [selectedTrace, setSelectedTrace] = useState<TraceSummary | null>(null);
  const [conversationFilter, setConversationFilter] = useState<string | undefined>();

  const handleTraceSelect = (trace: TraceSummary) => {
    setSelectedTrace(trace);
    setViewMode("details");
  };

  const handleBackToExplorer = () => {
    setSelectedTrace(null);
    setViewMode("explorer");
  };

  if (!installationId) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-infera-textSecondary">Initializing...</div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto custom-scrollbar">
      <div className="max-w-7xl mx-auto p-4 md:p-8 animate-[fadeIn_0.4s_ease-out]">
        
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center gap-3 mb-2">
            <Activity size={28} className="text-infera-accent2" />
            <h1 className="text-3xl font-semibold tracking-tight text-infera-textPrimary">Flight Recorder</h1>
          </div>
          <p className="text-infera-textSecondary max-w-2xl">
            Monitor and analyze AI request execution history. Inspect traces, events, performance metrics, and debugging information.
          </p>
        </div>

        {/* Navigation Tabs */}
        <div className="flex gap-2 mb-6 border-b border-infera-border pb-4">
          <button
            onClick={() => setViewMode("overview")}
            className={`px-4 py-2 font-medium text-sm rounded-t-lg transition-colors ${
              viewMode === "overview"
                ? "text-infera-accent2 border-b-2 border-infera-accent2"
                : "text-infera-textSecondary hover:text-infera-textPrimary"
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => setViewMode("explorer")}
            className={`px-4 py-2 font-medium text-sm rounded-t-lg transition-colors ${
              viewMode === "explorer"
                ? "text-infera-accent2 border-b-2 border-infera-accent2"
                : "text-infera-textSecondary hover:text-infera-textPrimary"
            }`}
          >
            Trace History
          </button>
          {selectedTrace && (
            <button
              onClick={() => setViewMode("details")}
              className={`px-4 py-2 font-medium text-sm rounded-t-lg transition-colors ${
                viewMode === "details"
                  ? "text-infera-accent2 border-b-2 border-infera-accent2"
                  : "text-infera-textSecondary hover:text-infera-textPrimary"
              }`}
            >
              Trace Details
            </button>
          )}
        </div>

        {/* Content */}
        <div className="space-y-6">
          {viewMode === "overview" && (
            <TraceOverview
              installationId={installationId}
              onExploreTraces={() => setViewMode("explorer")}
            />
          )}

          {viewMode === "explorer" && (
            <TraceExplorer
              installationId={installationId}
              conversationFilter={conversationFilter}
              onConversationFilterChange={setConversationFilter}
              onTraceSelect={handleTraceSelect}
            />
          )}

          {viewMode === "details" && selectedTrace && (
            <TraceDetailView
              trace={selectedTrace}
              installationId={installationId}
              onBack={handleBackToExplorer}
            />
          )}
        </div>
      </div>
    </div>
  );
}
