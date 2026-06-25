import { useState } from "react";

type Entry = { file: string; text: string };

export function ExtractedPanel({ entries }: { entries: Entry[] }) {
  const [open, setOpen] = useState(false);
  if (!entries.length) return null;

  return (
    <div style={{ marginTop: 8, borderRadius: 12, border: "1px solid #2a2a2a", overflow: "hidden" }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between",
          padding: "8px 14px", background: "#1a1a1a", border: "none", cursor: "pointer",
          color: "#666", fontSize: 10, textTransform: "uppercase", letterSpacing: "0.1em", fontWeight: 600,
        }}
      >
        <span>Extracted Text · {entries.length} file{entries.length > 1 ? "s" : ""}</span>
        <span style={{ color: "#444" }}>{open ? "▲" : "▼"}</span>
      </button>

      {open && (
        <div>
          {entries.map((e, i) => (
            <div key={i} style={{ borderTop: "1px solid #2a2a2a", padding: "10px 14px", background: "#141414" }}>
              <div style={{ color: "#818cf8", fontSize: 12, fontWeight: 600, marginBottom: 6 }}>{e.file}</div>
              <pre style={{
                color: "#888", fontSize: 12, lineHeight: 1.6,
                whiteSpace: "pre-wrap", wordBreak: "break-word",
                fontFamily: "monospace", margin: 0, maxHeight: 200, overflowY: "auto",
              }}>{e.text}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
