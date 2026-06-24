import { useState } from "react";

type Entry = { file: string; text: string };

export function ExtractedPanel({ entries }: { entries: Entry[] }) {
  const [open, setOpen] = useState(false);
  if (!entries.length) return null;

  return (
    <div className="mt-2 rounded-xl border border-border/60 overflow-hidden text-xs">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-3 py-2 bg-elevated/60 text-sub hover:text-purple-light transition-colors"
      >
        <span className="uppercase tracking-widest text-[10px] font-semibold">
          Extracted Text · {entries.length} file{entries.length > 1 ? "s" : ""}
        </span>
        <span className="text-muted">{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div className="divide-y divide-border/40">
          {entries.map((e, i) => (
            <div key={i} className="px-3 py-2 bg-surface/60">
              <div className="text-purple-light font-semibold mb-1">{e.file}</div>
              <pre className="text-sub whitespace-pre-wrap break-words leading-relaxed font-mono">{e.text}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
