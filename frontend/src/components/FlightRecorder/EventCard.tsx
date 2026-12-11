import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { ExecutionEvent } from "../../api/traces";
import {
  formatRelativeTime,
  formatDuration,
  humanizeEventType,
  getEventTypeColor,
} from "../../utils/traces";

interface EventCardProps {
  event: ExecutionEvent;
}

export function EventCard({ event }: EventCardProps) {
  const [expanded, setExpanded] = useState(false);
  const colors = getEventTypeColor(event.event_type);

  return (
    <div
      className={`border rounded-lg transition-all ${
        expanded
          ? `${colors.bg} ${colors.border} bg-infera-bg`
          : "bg-infera-card border-infera-border hover:border-infera-accent1/50"
      }`}
    >
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full text-left p-4 flex items-start justify-between gap-4"
      >
        {/* Timeline Dot + Content */}
        <div className="flex items-start gap-4 flex-1 min-w-0">
          <div className={`w-3 h-3 rounded-full mt-1.5 flex-shrink-0 ${colors.dot}`} />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="font-medium text-infera-textPrimary text-sm">
                {humanizeEventType(event.event_type)}
              </span>
              <span className="text-xs text-infera-textSecondary">
                {event.component_name}
              </span>
            </div>
            <div className="flex items-center gap-2 text-xs text-infera-textSecondary">
              <span>{formatRelativeTime(event.timestamp)}</span>
              {event.duration_ms != null && (
                <>
                  <span>•</span>
                  <span>{formatDuration(event.duration_ms)}</span>
                </>
              )}
              {event.status && (
                <>
                  <span>•</span>
                  <span
                    className={
                      event.status === "success"
                        ? "text-emerald-400"
                        : event.status === "failure"
                        ? "text-red-400"
                        : "text-yellow-400"
                    }
                  >
                    {event.status}
                  </span>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Expand/Collapse Icon + Error */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {event.error_message && (
            <span className="text-xs bg-red-500/20 text-red-400 px-2 py-1 rounded">
              Error
            </span>
          )}
          {Object.keys(event.metadata).length > 0 || event.error_message ? (
            expanded ? (
              <ChevronUp size={16} className="text-infera-textSecondary" />
            ) : (
              <ChevronDown size={16} className="text-infera-textSecondary" />
            )
          ) : null}
        </div>
      </button>

      {/* Expanded Content */}
      {expanded && (
        <div className="border-t border-infera-border px-4 py-3 space-y-3">
          {event.error_message && (
            <div className="bg-red-500/10 border border-red-500/30 rounded p-3">
              <p className="text-xs font-medium text-red-400 mb-1">Error</p>
              <p className="text-xs text-red-300 font-mono">{event.error_message}</p>
            </div>
          )}

          {Object.keys(event.metadata).length > 0 && (
            <div>
              <p className="text-xs font-medium text-infera-textSecondary mb-2 uppercase tracking-wide">
                Metadata
              </p>
              <div className="bg-infera-bg/50 rounded p-3 font-mono text-xs space-y-1">
                {Object.entries(event.metadata).map(([key, value]) => (
                  <div key={key} className="text-infera-textSecondary">
                    <span className="text-infera-accent2">{key}</span>
                    <span className="text-infera-textSecondary">: </span>
                    <span className="text-infera-textPrimary">
                      {typeof value === "object"
                        ? JSON.stringify(value)
                        : String(value)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
