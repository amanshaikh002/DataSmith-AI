import { KeyboardEvent, useRef, useState } from "react";

interface Props {
  onSubmit: (query: string, files: File[]) => void;
  disabled?: boolean;
  isEmpty?: boolean;
}

const FILE_PREVIEW_TYPES = ["image/jpeg","image/png","image/gif","image/webp"];

export function InputArea({ onSubmit, disabled, isEmpty }: Props) {
  const [query, setQuery]   = useState("");
  const [files, setFiles]   = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const fileRef  = useRef<HTMLInputElement>(null);
  const textRef  = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    if (disabled || (!query.trim() && !files.length)) return;
    onSubmit(query.trim(), files);
    setQuery("");
    setFiles([]);
    setPreviews([]);
    if (textRef.current) textRef.current.style.height = "auto";
  };

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSubmit(); }
  };

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const arr = Array.from(incoming);
    setFiles(prev => {
      const existing = new Set(prev.map(f => f.name));
      return [...prev, ...arr.filter(f => !existing.has(f.name))];
    });
    arr.forEach(f => {
      if (FILE_PREVIEW_TYPES.includes(f.type)) {
        const reader = new FileReader();
        reader.onload = e => setPreviews(p => [...p, e.target?.result as string]);
        reader.readAsDataURL(f);
      }
    });
  };

  const removeFile = (i: number) => {
    setFiles(p => p.filter((_,idx) => idx !== i));
    setPreviews(p => p.filter((_,idx) => idx !== i));
  };

  const autoResize = () => {
    if (textRef.current) {
      textRef.current.style.height = "auto";
      textRef.current.style.height = Math.min(textRef.current.scrollHeight, 130) + "px";
    }
  };

  const canSend = !disabled && (!!query.trim() || !!files.length);

  return (
    <div style={{
      padding: isEmpty ? "0 0 28px" : "0 0 20px",
      display: "flex", flexDirection: "column",
      alignItems: "center",
    }}>
      {/* Centering wrapper */}
      <div style={{
        width: "100%",
        maxWidth: isEmpty ? 600 : 760,
        padding: isEmpty ? "0" : "0 24px",
      }}>
      {/* Input card */}
      <div style={{
        background: "#1a1a1a",
        borderRadius: 20,
        border: "1px solid #2a2a2a",
        overflow: "hidden",
        boxShadow: "0 2px 20px rgba(0,0,0,0.4)",
      }}>
        {/* File previews inside card */}
        {files.length > 0 && (
          <div style={{ padding: "12px 16px 0", display: "flex", flexWrap: "wrap", gap: 8 }}>
            {files.map((f, i) => (
              <div key={i} style={{ position: "relative" }}>
                {previews[i] ? (
                  <div style={{ position: "relative" }}>
                    <img
                      src={previews[i]}
                      alt={f.name}
                      style={{ width: 80, height: 80, objectFit: "cover", borderRadius: 12, display: "block" }}
                    />
                    <button
                      onClick={() => removeFile(i)}
                      style={{
                        position: "absolute", top: -6, right: -6,
                        width: 20, height: 20, borderRadius: "50%",
                        background: "#444", border: "none", color: "#fff",
                        fontSize: 12, cursor: "pointer", display: "flex",
                        alignItems: "center", justifyContent: "center",
                      }}
                    >×</button>
                  </div>
                ) : (
                  <div style={{
                    display: "flex", alignItems: "center", gap: 6,
                    background: "#252525", borderRadius: 10, padding: "6px 10px",
                    fontSize: 12, color: "#aaa",
                  }}>
                    <span>{f.name.endsWith(".pdf") ? "📄" : f.name.endsWith(".mp3") || f.name.endsWith(".wav") ? "🎵" : "📎"}</span>
                    <span style={{ maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</span>
                    <button onClick={() => removeFile(i)} style={{ background: "none", border: "none", color: "#666", cursor: "pointer", fontSize: 14 }}>×</button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Bottom row: + | textarea | Flash | mic | send */}
        <div style={{ display: "flex", alignItems: "flex-end", gap: 8, padding: "12px 14px" }}>
          {/* Attach */}
          <button
            onClick={() => fileRef.current?.click()}
            disabled={disabled}
            title="Attach files"
            style={{
              flexShrink: 0, width: 36, height: 36, borderRadius: "50%",
              background: "transparent", border: "none", color: "#888",
              cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 22, fontWeight: 300, transition: "color 0.15s",
            }}
            onMouseEnter={e => (e.currentTarget.style.color = "#ccc")}
            onMouseLeave={e => (e.currentTarget.style.color = "#888")}
          >+</button>
          <input ref={fileRef} type="file" multiple accept="image/*,.pdf,audio/*" style={{ display: "none" }}
            onChange={e => addFiles(e.target.files)} />

          {/* Textarea */}
          <textarea
            ref={textRef}
            value={query}
            onChange={e => { setQuery(e.target.value); autoResize(); }}
            onKeyDown={handleKey}
            disabled={disabled}
            rows={1}
            placeholder="Ask anything..."
            style={{
              flex: 1, resize: "none", background: "transparent",
              border: "none", outline: "none",
              color: "#e3e3e3", fontSize: 15,
              lineHeight: 1.5, fontFamily: "inherit",
              minHeight: 24, maxHeight: 130,
              caretColor: "#818cf8",
            }}
          />

          {/* Model badge */}
          <div style={{
            display: "flex", alignItems: "center", gap: 4, flexShrink: 0,
            background: "#252525", borderRadius: 20, padding: "4px 10px",
            fontSize: 13, color: "#aaa", cursor: "pointer",
          }}>
            Flash
            <svg viewBox="0 0 24 24" style={{ width: 14, height: 14 }} fill="none" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
            </svg>
          </div>

          {/* Mic (decorative) */}
          <button style={{
            flexShrink: 0, width: 36, height: 36, borderRadius: "50%",
            background: "transparent", border: "none", color: "#888",
            cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} style={{ width: 20, height: 20 }}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 1a3 3 0 00-3 3v8a3 3 0 006 0V4a3 3 0 00-3-3z"/>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 01-14 0v-2M12 19v4M8 23h8"/>
            </svg>
          </button>

          {/* Send / Stop */}
          {disabled ? (
            <button style={{
              flexShrink: 0, width: 36, height: 36, borderRadius: "50%",
              background: "#fff", border: "none", color: "#000",
              cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
            }}>
              <svg viewBox="0 0 24 24" style={{ width: 14, height: 14 }} fill="currentColor">
                <rect x="4" y="4" width="16" height="16" rx="2"/>
              </svg>
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={!canSend}
              style={{
                flexShrink: 0, width: 36, height: 36, borderRadius: "50%",
                background: canSend ? "#4285f4" : "#252525",
                border: "none", cursor: canSend ? "pointer" : "default",
                display: "flex", alignItems: "center", justifyContent: "center",
                transition: "background 0.2s",
              }}
            >
              <svg viewBox="0 0 24 24" fill="none" stroke={canSend ? "#fff" : "#555"} strokeWidth={2.5} style={{ width: 16, height: 16 }}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M12 5l7 7-7 7"/>
              </svg>
            </button>
          )}
        </div>
      </div>

      {/* Footer hint */}
      <p style={{ textAlign: "center", fontSize: 11, color: "#383838", marginTop: 10 }}>
        Data-Smith AI · Groq llama-3.3-70b · Image · PDF · Audio
      </p>
      </div>{/* end centering wrapper */}
    </div>
  );
}
