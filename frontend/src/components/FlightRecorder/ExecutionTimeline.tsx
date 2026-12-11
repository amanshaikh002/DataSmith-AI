import { useState, useEffect } from "react";
import { fetchTraceEvents, ExecutionEvent } from "../../api/traces";
import { EventCard } from "./EventCard";

interface ExecutionTimelineProps {
  traceId: string;
  installationId: string;
}

export function ExecutionTimeline({
  traceId,
  installationId,
}: ExecutionTimelineProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [events, setEvents] = useState<ExecutionEvent[]>([]);

  useEffect(() => {
    loadEvents();
  }, [traceId]);

  async function loadEvents() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchTraceEvents(traceId, installationId, { limit: 1000 });
      if (response.status === "ok") {
        setEvents(response.data);
      } else {
        setError(response.error || "Failed to load events");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load events");
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-20 bg-infera-card border border-infera-border rounded-lg animate-pulse"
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
          onClick={loadEvents}
          className="ml-4 px-3 py-1 bg-red-500/20 hover:bg-red-500/30 rounded text-xs font-medium transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="text-center py-8 bg-infera-card/50 border border-infera-border rounded-lg text-infera-textSecondary">
        No events recorded
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {events.map((event) => (
        <EventCard key={event.event_id} event={event} />
      ))}
    </div>
  );
}
