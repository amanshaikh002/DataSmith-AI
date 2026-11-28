import { useEffect, useState } from "react";
import { CheckCircle, AlertCircle, Clock, Zap, ChevronDown, ChevronUp } from "lucide-react";

interface Task {
  task_id: string;
  task_name: string;
  description: string;
  task_type: string;
  status: "pending" | "running" | "completed" | "failed" | "skipped";
  tool: string;
  duration_ms?: number;
  error?: string;
  result_summary?: string;
  dependencies?: string[];
}

interface TaskPlan {
  plan_id: string;
  total_tasks: number;
  completed_tasks: number;
  failed_tasks: number;
  skipped_tasks: number;
  overall_status: string;
  total_duration_ms?: number;
  tasks?: Task[];
}

interface TaskExecutionPanelProps {
  plan?: TaskPlan;
  events: any[];
  isLive?: boolean;
}

export function TaskExecutionPanel({ plan, events, isLive = true }: TaskExecutionPanelProps) {
  const [expandedTasks, setExpandedTasks] = useState<Set<string>>(new Set());
  const [localPlan, setLocalPlan] = useState<TaskPlan | null>(plan || null);

  // Update local plan from events
  useEffect(() => {
    const latestPlan = events
      .filter((e) => e.type === "plan_created" || e.type === "plan_completed")
      .pop();

    if (latestPlan) {
      if (latestPlan.type === "plan_created") {
        setLocalPlan({
          plan_id: latestPlan.plan_id,
          total_tasks: latestPlan.total_tasks,
          completed_tasks: 0,
          failed_tasks: 0,
          skipped_tasks: 0,
          overall_status: "in_progress",
          tasks: latestPlan.tasks || [],
        });
      } else if (latestPlan.type === "plan_completed") {
        setLocalPlan((prev) =>
          prev
            ? {
                ...prev,
                completed_tasks: latestPlan.completed_tasks,
                failed_tasks: latestPlan.failed_tasks,
                skipped_tasks: latestPlan.skipped_tasks,
                overall_status: latestPlan.overall_status,
                total_duration_ms: latestPlan.total_duration_ms,
              }
            : null
        );
      }
    }
  }, [events]);

  if (!localPlan) {
    return null;
  }

  const toggleTask = (taskId: string) => {
    const newExpanded = new Set(expandedTasks);
    if (newExpanded.has(taskId)) {
      newExpanded.delete(taskId);
    } else {
      newExpanded.add(taskId);
    }
    setExpandedTasks(newExpanded);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "text-green-400";
      case "running":
        return "text-blue-400 animate-pulse";
      case "failed":
        return "text-red-400";
      case "skipped":
        return "text-gray-400";
      default:
        return "text-gray-500";
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle size={16} className="text-green-400" />;
      case "running":
        return <Zap size={16} className="text-blue-400 animate-spin" />;
      case "failed":
        return <AlertCircle size={16} className="text-red-400" />;
      case "skipped":
        return <Clock size={16} className="text-gray-400" />;
      default:
        return <Clock size={16} className="text-gray-500" />;
    }
  };

  const progressPercent = Math.round(
    ((localPlan.completed_tasks + localPlan.failed_tasks + localPlan.skipped_tasks) /
      localPlan.total_tasks) *
      100
  );

  return (
    <div className="bg-infera-bg border border-infera-border rounded-lg p-5 space-y-4">
      {/* Header */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-infera-text">Task Execution Plan</h3>
          <span className="text-xs font-medium px-2 py-1 rounded bg-infera-accent2/20 text-infera-accent2">
            {localPlan.total_tasks} tasks
          </span>
        </div>

        {/* Progress Bar */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs text-infera-textSecondary">
            <span>Progress</span>
            <span>
              {localPlan.completed_tasks} completed • {localPlan.failed_tasks} failed •{" "}
              {localPlan.skipped_tasks} skipped
            </span>
          </div>
          <div className="w-full h-2 bg-infera-border rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-infera-accent1 to-infera-accent2 transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        {/* Status Summary */}
        <div className="flex gap-3 text-xs">
          <div className="flex items-center gap-1 text-green-400">
            <CheckCircle size={12} />
            {localPlan.completed_tasks} Completed
          </div>
          <div className="flex items-center gap-1 text-red-400">
            <AlertCircle size={12} />
            {localPlan.failed_tasks} Failed
          </div>
          <div className="flex items-center gap-1 text-gray-400">
            <Clock size={12} />
            {localPlan.skipped_tasks} Skipped
          </div>
          {localPlan.total_duration_ms && (
            <div className="flex items-center gap-1 text-infera-textSecondary ml-auto">
              <Zap size={12} />
              {(localPlan.total_duration_ms / 1000).toFixed(2)}s
            </div>
          )}
        </div>
      </div>

      {/* Task List */}
      <div className="space-y-2 max-h-96 overflow-y-auto">
        {localPlan.tasks && localPlan.tasks.length > 0 ? (
          localPlan.tasks.map((task) => (
            <div key={task.task_id} className="bg-infera-border/50 rounded border border-infera-border hover:border-infera-accent2/50 transition-colors">
              {/* Task Header - Clickable */}
              <button
                onClick={() => toggleTask(task.task_id)}
                className="w-full px-3 py-2 flex items-center gap-2 hover:bg-infera-border/30 transition-colors text-left"
              >
                <div className="flex-shrink-0">{getStatusIcon(task.status)}</div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-sm text-infera-text truncate">{task.task_name}</span>
                    <span className="text-xs px-1.5 py-0.5 rounded bg-infera-bg text-infera-textSecondary whitespace-nowrap">
                      {task.task_type}
                    </span>
                  </div>
                  {task.description && (
                    <p className="text-xs text-infera-textSecondary truncate mt-0.5">{task.description}</p>
                  )}
                </div>

                {task.duration_ms && (
                  <div className="text-xs text-infera-textSecondary whitespace-nowrap">{task.duration_ms}ms</div>
                )}

                <div className="flex-shrink-0">
                  {expandedTasks.has(task.task_id) ? (
                    <ChevronUp size={16} className="text-infera-textSecondary" />
                  ) : (
                    <ChevronDown size={16} className="text-infera-textSecondary" />
                  )}
                </div>
              </button>

              {/* Task Details - Expanded */}
              {expandedTasks.has(task.task_id) && (
                <div className="px-3 py-2 bg-infera-bg/50 border-t border-infera-border text-xs space-y-2">
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <span className="text-infera-textSecondary">ID:</span>
                      <span className="ml-1 text-infera-text font-mono">{task.task_id}</span>
                    </div>
                    <div>
                      <span className="text-infera-textSecondary">Tool:</span>
                      <span className="ml-1 text-infera-text">{task.tool}</span>
                    </div>
                  </div>

                  {task.dependencies && task.dependencies.length > 0 && (
                    <div>
                      <span className="text-infera-textSecondary">Depends on:</span>
                      <span className="ml-1 text-infera-text">{task.dependencies.join(", ")}</span>
                    </div>
                  )}

                  {task.error && (
                    <div className="mt-2 p-2 rounded bg-red-400/10 border border-red-400/30">
                      <span className="text-red-400">Error:</span>
                      <span className="ml-1 text-red-300">{task.error}</span>
                    </div>
                  )}

                  {task.result_summary && (
                    <div className="mt-2 p-2 rounded bg-green-400/10 border border-green-400/30">
                      <span className="text-green-400">Result:</span>
                      <p className="ml-1 text-green-300 whitespace-pre-wrap break-words">{task.result_summary}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))
        ) : (
          <p className="text-xs text-infera-textSecondary py-4 text-center">No tasks in plan</p>
        )}
      </div>

      {/* Footer - Status Message */}
      {isLive && (
        <div className="text-xs text-infera-textSecondary pt-2 border-t border-infera-border">
          {localPlan.overall_status === "in_progress" && (
            <div className="flex items-center gap-2 text-blue-400">
              <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse" />
              Execution in progress...
            </div>
          )}
          {localPlan.overall_status === "completed" && (
            <div className="flex items-center gap-2 text-green-400">
              <CheckCircle size={14} />
              All tasks completed successfully
            </div>
          )}
          {localPlan.overall_status === "partial_failure" && (
            <div className="flex items-center gap-2 text-yellow-400">
              <AlertCircle size={14} />
              Some tasks failed or were skipped
            </div>
          )}
        </div>
      )}
    </div>
  );
}
