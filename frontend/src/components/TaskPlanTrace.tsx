import { CheckCircle2, Loader2, AlertTriangle, Circle, Zap } from "lucide-react";
import { TaskPlan, Task } from "../hooks/useSSEChat";

interface TaskPlanTraceProps {
  taskPlan: TaskPlan;
  isStreaming?: boolean;
}

function TaskStatus({ status }: { status: string }) {
  if (status === "completed") return <CheckCircle2 size={14} className="text-emerald-400" />;
  if (status === "running") return <Loader2 size={14} className="text-infera-accent2 animate-spin" />;
  if (status === "failed") return <AlertTriangle size={14} className="text-red-400" />;
  if (status === "skipped") return <Circle size={14} className="text-gray-500" />;
  return <Circle size={14} className="text-gray-600" />;
}

function DependencyIndicator({ task, allTasks }: { task: Task; allTasks: Task[] }) {
  if (!task.dependencies || task.dependencies.length === 0) {
    return null;
  }

  const depStatus = task.dependencies
    .map((depId) => allTasks.find((t) => t.task_id === depId)?.status)
    .filter(Boolean);

  const allDepsDone = depStatus.every((s) => s === "completed");
  const hasFailedDep = depStatus.includes("failed");

  return (
    <div className="flex items-center gap-1.5 text-[11px]">
      <Zap size={11} className={hasFailedDep ? "text-red-400" : allDepsDone ? "text-emerald-400/60" : "text-gray-500"} />
      <span className="text-infera-textSecondary/60">
        Wait{hasFailedDep ? "s (blocked)" : allDepsDone ? "s (ready)" : "ing"} for{" "}
        {task.dependencies.map((id) => id.replace("task_", "")).join(", ")}
      </span>
    </div>
  );
}

export function TaskPlanTrace({ taskPlan, isStreaming = false }: TaskPlanTraceProps) {
  if (!taskPlan || !taskPlan.tasks || taskPlan.tasks.length === 0) {
    return null;
  }

  const tasks = taskPlan.tasks;
  const isComplete = taskPlan.overall_status === "completed" || taskPlan.overall_status === "partial_failure";
  const completedCount = tasks.filter((t) => t.status === "completed").length;
  const failedCount = tasks.filter((t) => t.status === "failed").length;

  return (
    <div className="mb-4 premium-card overflow-hidden border border-infera-accent1/20">
      {/* Header */}
      <div className="px-3.5 py-2.5 border-b border-infera-border flex items-center justify-between bg-infera-bg2/60">
        <div className="flex items-center gap-2">
          <Zap size={14} className="text-infera-accent2" />
          <span className="text-[11px] font-semibold tracking-wider uppercase text-infera-textSecondary">
            Task Execution Plan
          </span>
        </div>
        <span className="text-[11px] text-infera-accent2 bg-infera-accent1/10 border border-infera-accent1/20 px-2 py-0.5 rounded-full font-mono">
          {completedCount}/{tasks.length} tasks
        </span>
      </div>

      {/* Plan Summary */}
      <div className="px-3.5 py-2.5 border-b border-infera-border bg-infera-bg2/30 text-[12px] text-infera-textSecondary/70 flex items-center justify-between">
        <span>Plan {taskPlan.plan_id?.slice(0, 8)}...</span>
        {taskPlan.total_duration_ms !== undefined && isComplete && (
          <span className="font-mono text-infera-textSecondary/80">{taskPlan.total_duration_ms}ms total</span>
        )}
      </div>

      {/* Task List */}
      <div className="p-3 flex flex-col gap-3">
        {tasks.map((task, idx) => (
          <div key={task.task_id} className="flex items-start gap-3">
            {/* Timeline connector */}
            <div className="flex flex-col items-center mt-0.5">
              <div className="text-infera-textSecondary">
                <TaskStatus status={task.status} />
              </div>
              {idx < tasks.length - 1 && (
                <div className="w-px h-10 bg-infera-border/40 mt-1" />
              )}
            </div>

            {/* Task details */}
            <div className="flex-1 min-w-0">
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[13px] font-semibold text-infera-textPrimary/90">
                      {task.task_name}
                    </span>
                    <span className="text-[11px] px-1.5 py-0.5 rounded bg-infera-bg2 text-infera-textSecondary/70 font-mono">
                      {task.task_type}
                    </span>
                  </div>
                  <div className="text-[12px] text-infera-textSecondary/70 mb-1.5">
                    {task.description}
                  </div>
                  
                  {/* Dependency info */}
                  {task.dependencies && task.dependencies.length > 0 && (
                    <DependencyIndicator task={task} allTasks={tasks} />
                  )}

                  {/* Error info */}
                  {task.status === "failed" && task.error && (
                    <div className="text-[11px] text-red-400 mt-1.5">
                      ✗ {task.error}
                    </div>
                  )}

                  {/* Result preview */}
                  {task.status === "completed" && task.result_summary && (
                    <div className="text-[11px] text-infera-textSecondary/70 mt-1.5 truncate max-w-full">
                      ↳ {task.result_summary}
                    </div>
                  )}
                </div>

                {/* Duration badge */}
                {task.duration_ms !== undefined && task.status === "completed" && (
                  <span className="text-[11px] font-mono text-infera-textSecondary/60 shrink-0 whitespace-nowrap">
                    {task.duration_ms}ms
                  </span>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Footer summary */}
      {isComplete && (
        <div className="px-3.5 py-2.5 border-t border-infera-border bg-infera-bg2/30 text-[12px] flex items-center justify-between text-infera-textSecondary/70">
          <span>
            {completedCount} completed
            {failedCount > 0 && ` · ${failedCount} failed`}
          </span>
          <span className="font-semibold text-emerald-400">✓ Plan Complete</span>
        </div>
      )}

      {/* Streaming indicator */}
      {isStreaming && !isComplete && (
        <div className="px-3.5 py-2.5 border-t border-infera-border bg-infera-accent1/5 text-[12px] text-infera-accent2 flex items-center gap-2">
          <Loader2 size={12} className="animate-spin" />
          <span>Executing tasks...</span>
        </div>
      )}
    </div>
  );
}
