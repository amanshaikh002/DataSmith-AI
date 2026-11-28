import { FileText, Image as ImageIcon, Music, Paperclip, X, Loader2, CheckCircle2, AlertTriangle } from "lucide-react";

export interface AttachmentCardProps {
  file: File;
  previewUrl?: string;
  status?: "ready" | "processing" | "done" | "error";
  onRemove?: () => void;
}

function getFileMeta(file: File) {
  const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
  if (ext === "pdf" || file.type === "application/pdf") {
    return { typeLabel: "PDF", icon: <FileText size={16} className="text-red-400" />, badgeClass: "text-red-300 bg-red-500/10 border-red-500/20" };
  }
  if (file.type.startsWith("image/") || ["jpg", "jpeg", "png", "gif", "webp"].includes(ext)) {
    return { typeLabel: "IMAGE", icon: <ImageIcon size={16} className="text-emerald-400" />, badgeClass: "text-emerald-300 bg-emerald-500/10 border-emerald-500/20" };
  }
  if (file.type.startsWith("audio/") || ["mp3", "wav", "m4a", "ogg", "flac", "webm"].includes(ext)) {
    return { typeLabel: "AUDIO", icon: <Music size={16} className="text-indigo-400" />, badgeClass: "text-indigo-300 bg-indigo-500/10 border-indigo-500/20" };
  }
  return { typeLabel: "TEXT", icon: <Paperclip size={16} className="text-blue-400" />, badgeClass: "text-blue-300 bg-blue-500/10 border-blue-500/20" };
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function AttachmentCard({ file, previewUrl, status = "ready", onRemove }: AttachmentCardProps) {
  const meta = getFileMeta(file);

  return (
    <div className="group flex items-center gap-2.5 bg-infera-bg2 border border-infera-border hover:border-infera-accent1/40 rounded-xl pl-2 pr-2 py-1.5 transition-colors max-w-[230px]">
      {previewUrl ? (
        <img
          src={previewUrl}
          alt={file.name}
          className="w-9 h-9 object-cover rounded-lg border border-infera-border shrink-0"
        />
      ) : (
        <div className="w-9 h-9 rounded-lg bg-infera-card border border-infera-border flex items-center justify-center shrink-0">
          {meta.icon}
        </div>
      )}

      <div className="flex flex-col min-w-0 flex-1">
        <span className="text-[12px] font-medium text-infera-textPrimary truncate" title={file.name}>
          {file.name}
        </span>
        <div className="flex items-center gap-1.5 mt-0.5">
          <span className={`text-[9px] font-semibold tracking-wider px-1.5 py-0.2 rounded border ${meta.badgeClass}`}>
            {meta.typeLabel}
          </span>
          <span className="text-[10px] text-infera-textSecondary">{formatSize(file.size)}</span>
          {status === "processing" && <Loader2 size={11} className="text-infera-accent2 animate-spin" />}
          {status === "done" && <CheckCircle2 size={11} className="text-emerald-400" />}
          {status === "error" && <AlertTriangle size={11} className="text-red-400" />}
        </div>
      </div>

      {onRemove && (
        <button
          type="button"
          onClick={onRemove}
          className="p-1 text-infera-textSecondary hover:text-white rounded-md hover:bg-infera-card transition-colors shrink-0"
          title={`Remove ${file.name}`}
        >
          <X size={13} />
        </button>
      )}
    </div>
  );
}
