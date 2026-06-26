import { KeyboardEvent, useRef, useState } from "react";

interface Props {
  onSubmit: (query: string, files: File[]) => void;
  disabled?: boolean;
  isEmpty?: boolean;
}

const FILE_PREVIEW_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"];

export function InputArea({ onSubmit, disabled, isEmpty }: Props) {
  const [query, setQuery]     = useState("");
  const [files, setFiles]     = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);
  const textRef = useRef<HTMLTextAreaElement>(null);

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
    setFiles(p => p.filter((_, idx) => idx !== i));
    setPreviews(p => p.filter((_, idx) => idx !== i));
  };

  const autoResize = () => {
    if (textRef.current) {
      textRef.current.style.height = "auto";
      textRef.current.style.height = Math.min(textRef.current.scrollHeight, 130) + "px";
    }
  };

  const canSend = !disabled && (!!query.trim() || !!files.length);

  const fileIcon = (f: File) =>
    f.name.endsWith(".pdf") ? "📄"
    : f.name.endsWith(".mp3") || f.name.endsWith(".wav") || f.name.endsWith(".m4a") ? "🎵"
    : "📎";

  return (
    <div className={`input-outer${isEmpty ? "" : " input-outer-compact"}`}>
      <div
        className="input-centering"
        style={{ maxWidth: isEmpty ? 620 : 780, padding: isEmpty ? "0" : "0 24px" }}
      >
        {/* Glass card */}
        <div className="input-card">
          {/* Animated gradient border layer */}
          <div className="input-card-glow" />

          {/* File attachments */}
          {files.length > 0 && (
            <div className="file-previews">
              {files.map((f, i) => (
                <div key={i} style={{ position: "relative" }}>
                  {previews[i] ? (
                    <div style={{ position: "relative" }}>
                      <img
                        src={previews[i]}
                        alt={f.name}
                        style={{ width: 76, height: 76, objectFit: "cover", borderRadius: 12, display: "block", border: "1px solid rgba(255,255,255,0.1)" }}
                      />
                      <button
                        onClick={() => removeFile(i)}
                        style={{
                          position: "absolute", top: -6, right: -6,
                          width: 20, height: 20, borderRadius: "50%",
                          background: "rgba(30,30,40,0.9)", border: "1px solid rgba(255,255,255,0.15)",
                          color: "#ccc", fontSize: 12, cursor: "pointer",
                          display: "flex", alignItems: "center", justifyContent: "center",
                        }}
                      >×</button>
                    </div>
                  ) : (
                    <div className="file-chip">
                      <span>{fileIcon(f)}</span>
                      <span style={{ maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</span>
                      <button
                        onClick={() => removeFile(i)}
                        style={{ background: "none", border: "none", color: "rgba(255,255,255,0.4)", cursor: "pointer", fontSize: 14, lineHeight: 1 }}
                      >×</button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Input row: attach | textarea | send */}
          <div className="input-row">
            {/* Attach */}
            <button
              className="btn-attach"
              onClick={() => fileRef.current?.click()}
              disabled={disabled}
              title="Attach files"
            >
              +
            </button>
            <input
              ref={fileRef}
              type="file"
              multiple
              accept="image/*,.pdf,audio/*"
              style={{ display: "none" }}
              onChange={e => addFiles(e.target.files)}
            />

            {/* Textarea */}
            <textarea
              ref={textRef}
              className="chat-textarea"
              value={query}
              onChange={e => { setQuery(e.target.value); autoResize(); }}
              onKeyDown={handleKey}
              disabled={disabled}
              rows={1}
              placeholder="Ask anything..."
            />

            {/* Send / Stop */}
            {disabled ? (
              <button className="btn-send btn-send-stop" title="Stop">
                <svg viewBox="0 0 24 24" style={{ width: 14, height: 14 }} fill="#1a1a2e">
                  <rect x="5" y="5" width="14" height="14" rx="2" />
                </svg>
              </button>
            ) : (
              <button
                className={`btn-send ${canSend ? "btn-send-active" : "btn-send-inactive"}`}
                onClick={handleSubmit}
                disabled={!canSend}
                title="Send"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke={canSend ? "#fff" : "rgba(255,255,255,0.25)"} strokeWidth={2.2} style={{ width: 16, height: 16 }}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M12 5l7 7-7 7" />
                </svg>
              </button>
            )}
          </div>
        </div>

        <p className="footer-hint">Data-Smith AI · Image · PDF · Audio</p>
      </div>
    </div>
  );
}
