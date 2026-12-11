/**
 * Utility functions for trace data formatting and analysis
 */

/**
 * Format ISO 8601 timestamp to relative time (e.g., "2 min ago", "3 hours ago")
 */
export function formatRelativeTime(isoTimestamp: string): string {
  const date = new Date(isoTimestamp);
  const now = new Date();
  const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (seconds < 60) return "Just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min${minutes > 1 ? "s" : ""} ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hour${hours > 1 ? "s" : ""} ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days} day${days > 1 ? "s" : ""} ago`;
  return date.toLocaleDateString();
}

/**
 * Format milliseconds to human-readable duration
 */
export function formatDuration(ms: number | null | undefined): string {
  if (!ms) return "—";
  if (ms < 1000) return `${Math.round(ms)}ms`;
  const seconds = ms / 1000;
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const minutes = seconds / 60;
  return `${minutes.toFixed(1)}m`;
}

/**
 * Shorten trace ID for display (show first 8 chars)
 */
export function shortenTraceId(traceId: string): string {
  return traceId.substring(0, 8) + "...";
}

/**
 * Get color for execution status badge
 */
export function getStatusColor(status: string): string {
  switch (status.toLowerCase()) {
    case "success":
      return "bg-emerald-500/10 text-emerald-400 border-emerald-500/30";
    case "failure":
    case "failed":
      return "bg-red-500/10 text-red-400 border-red-500/30";
    case "in_progress":
      return "bg-yellow-500/10 text-yellow-400 border-yellow-500/30";
    default:
      return "bg-gray-500/10 text-gray-400 border-gray-500/30";
  }
}

/**
 * Get color for event type
 */
export function getEventTypeColor(eventType: string): {
  bg: string;
  border: string;
  dot: string;
} {
  if (eventType.startsWith("NODE_")) {
    return {
      bg: "bg-blue-500/10",
      border: "border-blue-500/50",
      dot: "bg-blue-400",
    };
  }
  if (eventType.startsWith("LLM_")) {
    return {
      bg: "bg-purple-500/10",
      border: "border-purple-500/50",
      dot: "bg-purple-400",
    };
  }
  if (eventType.startsWith("TOOL_")) {
    return {
      bg: "bg-cyan-500/10",
      border: "border-cyan-500/50",
      dot: "bg-cyan-400",
    };
  }
  if (eventType.startsWith("TASK_")) {
    return {
      bg: "bg-amber-500/10",
      border: "border-amber-500/50",
      dot: "bg-amber-400",
    };
  }
  return {
    bg: "bg-gray-500/10",
    border: "border-gray-500/50",
    dot: "bg-gray-400",
  };
}

/**
 * Humanize event type name
 */
export function humanizeEventType(eventType: string): string {
  return eventType
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ");
}

/**
 * Calculate average duration from traces
 */
export function calculateAverageDuration(durations: (number | null | undefined)[]): number {
  const valid = durations.filter((d) => d != null) as number[];
  if (valid.length === 0) return 0;
  return valid.reduce((a, b) => a + b, 0) / valid.length;
}

/**
 * Calculate success rate from trace statuses
 */
export function calculateSuccessRate(statuses: string[]): number {
  if (statuses.length === 0) return 0;
  const successful = statuses.filter((s) => s.toLowerCase() === "success").length;
  return (successful / statuses.length) * 100;
}

/**
 * Get human-readable metric value or "—" if null/undefined
 */
export function formatMetric(value: number | null | undefined): string {
  if (value == null) return "—";
  if (value > 1000) {
    return (value / 1000).toFixed(1) + "K";
  }
  return String(value);
}

/**
 * Copy text to clipboard
 */
export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
