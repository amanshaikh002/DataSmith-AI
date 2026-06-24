import { useState } from "react";

type ExtractedEntry = { file: string; text: string };

export function ExtractedPanel({ entries }: { entries: ExtractedEntry[] }) {
  const [open, setOpen] = useState(false);
  if (!entries.length) return null;
  return (
    <div className="mt-2 rounded-lg border border-gray-700 text-xs overflow-hidden">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-3 py-2 bg-gray-800/70 text-gray-400 hover:text-gray-200 transition-colors"
      >
        <span className="font-semibold uppercase tracking-wider text-[11px]">
          Extracted Text ({entries.length} file{entries.length > 1 ? "s" : ""})
        </span>
        <span>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="divide-y divide-gray-700">
          {entries.map((e, i) => (
            <div key={i} className="px-3 py-2 bg-gray-900/60">
              <div className="text-blue-400 font-semibold mb-1">{e.file}</div>
              <pre className="text-gray-300 whitespace-pre-wrap break-words leading-relaxed">{e.text}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
