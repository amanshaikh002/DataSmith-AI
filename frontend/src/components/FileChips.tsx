const EXT_ICON: Record<string, string> = {
  pdf: "📄", mp3: "🎵", wav: "🎵", m4a: "🎵", ogg: "🎵",
  jpg: "🖼️", jpeg: "🖼️", png: "🖼️", gif: "🖼️", webp: "🖼️",
};
function icon(name: string) {
  return EXT_ICON[name.split(".").pop()?.toLowerCase() ?? ""] ?? "📎";
}

export function FileChips({ files, onRemove }: { files: File[]; onRemove: (i: number) => void }) {
  if (!files.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {files.map((f, i) => (
        <span
          key={i}
          className="inline-flex items-center gap-1.5 rounded-full bg-elevated border border-border px-3 py-1 text-xs text-purple-light"
        >
          <span>{icon(f.name)}</span>
          <span className="max-w-[140px] truncate">{f.name}</span>
          <button
            onClick={() => onRemove(i)}
            className="text-muted hover:text-red-400 transition-colors ml-0.5 font-bold leading-none"
          >
            ×
          </button>
        </span>
      ))}
    </div>
  );
}
