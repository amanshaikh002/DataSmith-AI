const FILE_ICON: Record<string, string> = {
  pdf: "📄",
  mp3: "🎵",
  wav: "🎵",
  m4a: "🎵",
  jpg: "🖼️",
  jpeg: "🖼️",
  png: "🖼️",
};
function icon(name: string) {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  return FILE_ICON[ext] ?? "📎";
}

export function FileChips({ files, onRemove }: { files: File[]; onRemove: (i: number) => void }) {
  if (!files.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5 px-3 pt-2">
      {files.map((f, i) => (
        <span
          key={i}
          className="inline-flex items-center gap-1 rounded-full bg-gray-700 border border-gray-600 px-2.5 py-1 text-xs text-gray-200"
        >
          {icon(f.name)} {f.name}
          <button
            onClick={() => onRemove(i)}
            className="ml-1 text-gray-400 hover:text-red-400 transition-colors font-bold"
          >
            ✕
          </button>
        </span>
      ))}
    </div>
  );
}
