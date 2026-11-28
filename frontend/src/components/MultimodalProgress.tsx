import { CheckCircle2, Loader2, Circle, AlertTriangle, Layers } from "lucide-react";
import { FusionStatus, ModalityStatus } from "../hooks/useSSEChat";

interface MultimodalProgressProps {
  modalityStatuses?: ModalityStatus[];
  fusionStatus?: FusionStatus;
  isStreaming?: boolean;
  hasContent?: boolean;
}

function modalityVerb(fileType: string, status: ModalityStatus["status"]): string {
  const map: Record<string, Record<string, string>> = {
    pdf:   { pending: "Document queued",   processing: "Document processing", done: "Document processed", error: "Document failed" },
    image: { pending: "Image queued",      processing: "Image analyzing",     done: "Image analyzed",     error: "Image failed" },
    audio: { pending: "Audio queued",      processing: "Audio processing",    done: "Audio transcribed",  error: "Audio failed" },
    text:  { pending: "Text queued",       processing: "Text processing",     done: "Text processed",     error: "Text failed" },
    url:   { pending: "Source queued",     processing: "Source fetching",     done: "Source processed",   error: "Source failed" },
  };
  return map[fileType]?.[status] ?? `Input ${status}`;
}

function StageIcon({ status }: { status: "pending" | "processing" | "running" | "done" | "error" }) {
  if (status === "done") return <CheckCircle2 size={14} className="text-emerald-400 shrink-0" />;
  if (status === "processing" || status === "running") return <Loader2 size={14} className="text-infera-accent2 animate-spin shrink-0" />;
  if (status === "error") return <AlertTriangle size={14} className="text-red-400 shrink-0" />;
  return <Circle size={14} className="text-infera-textSecondary/40 shrink-0" />;
}

export function MultimodalProgress({
  modalityStatuses = [],
  fusionStatus,
  isStreaming = false,
  hasContent = false,
}: MultimodalProgressProps) {
  if (!modalityStatuses.length && !fusionStatus) return null;

  const allModalitiesSettled = modalityStatuses.every((m) => m.status === "done" || m.status === "error");
  const showResponseStage = modalityStatuses.length > 0 && (allModalitiesSettled || !isStreaming || hasContent);
  const responseStatus: "pending" | "running" | "done" =
    !isStreaming && hasContent ? "done" : allModalitiesSettled && isStreaming ? "running" : "pending";

  return (
    <div className="mb-4 premium-card overflow-hidden border border-infera-border bg-[#0A0B10]">
      <div className="px-3.5 py-2.5 border-b border-infera-border flex items-center justify-between bg-infera-bg2/60">
        <div className="flex items-center gap-2">
          <Layers size={14} className="text-infera-accent2" />
          <span className="text-[11px] font-semibold tracking-wider uppercase text-infera-textSecondary">
            Multimodal Pipeline
          </span>
        </div>
        {fusionStatus?.status === "done" && (
          <span className="text-[11px] text-infera-accent3 bg-infera-accent1/10 border border-infera-accent1/20 px-2 py-0.5 rounded-full">
            Cross-Modal Fusion ({fusionStatus.modalities.length} modalities)
          </span>
        )}
      </div>

      <div className="p-3 flex flex-col gap-2">
        {modalityStatuses.map((m, idx) => (
          <div key={`${m.file}-${idx}`} className="flex items-start justify-between gap-3 text-[12px]">
            <div className="flex items-center gap-2.5 min-w-0">
              <StageIcon status={m.status} />
              <span className={m.status === "error" ? "text-red-300 font-medium" : m.status === "done" ? "text-infera-textPrimary/90" : "text-infera-textSecondary"}>
                {modalityVerb(m.file_type, m.status)}
              </span>
              <span className="text-infera-textSecondary/70 truncate font-mono text-[11px]" title={m.file}>
                ({m.file})
              </span>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {m.error && (
                <span className="text-[11px] text-red-400 truncate max-w-[180px]" title={m.error}>
                  {m.error}
                </span>
              )}
              {m.duration_ms !== undefined && (
                <span className="text-[11px] font-mono text-infera-textSecondary/60">{m.duration_ms}ms</span>
              )}
            </div>
          </div>
        ))}

        {fusionStatus && (
          <div className="flex items-center justify-between gap-3 text-[12px]">
            <div className="flex items-center gap-2.5">
              <StageIcon status={fusionStatus.status} />
              <span className={fusionStatus.status === "error" ? "text-red-300" : fusionStatus.status === "done" ? "text-infera-textPrimary/90" : "text-infera-accent2"}>
                Information fusion
              </span>
              {fusionStatus.status === "done" && (
                <span className="text-[11px] text-infera-textSecondary/70">
                  ({fusionStatus.correlations_count ?? 0} correlations
                  {fusionStatus.contradictions_count ? ` · ${fusionStatus.contradictions_count} contradictions` : ""})
                </span>
              )}
            </div>
            {fusionStatus.duration_ms !== undefined && (
              <span className="text-[11px] font-mono text-infera-textSecondary/60">{fusionStatus.duration_ms}ms</span>
            )}
          </div>
        )}

        {showResponseStage && (
          <div className="flex items-center justify-between gap-3 text-[12px]">
            <div className="flex items-center gap-2.5">
              <StageIcon status={responseStatus} />
              <span className={responseStatus === "done" ? "text-infera-textPrimary/90" : "text-infera-textSecondary"}>
                Response generation
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
