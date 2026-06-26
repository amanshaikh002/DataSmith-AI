import { KeyboardEvent, useRef, useState } from "react";

interface Props {
  onSubmit: (query: string, files: File[]) => void;
  disabled?: boolean;
  isEmpty?: boolean;
}

const FILE_PREVIEW_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"];

export function InputArea({ onSubmit, disabled, isEmpty }: Props) {
  const [query, setQuery]       = useState("");
  const [files, setFiles]       = useState<File[]>([]);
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

  const fileIcon = (f: File) =>
    f.name.endsWith(".pdf") ? "📄"
    : f.name.endsWith(".mp3") || f.name.endsWith(".wav") || f.name.endsWith(".m4a") ? "🎵"
    : "📎";

  const canSend = !disabled && (!!query.trim() || !!files.length);
  const hasFiles = files.length > 0;

  return (
    <div className={`input-outer${isEmpty ? "" : " input-outer-compact"}`}>
      <div
        className="input-centering"
        style={{ maxWidth: isEmpty ? 640 : 780, padding: isEmpty ? "0" : "0 24px" }}
      >
        {/* Pill card — wider border-radius when no files attached */}
        <div className={`input-card${hasFiles ? " input-card-expanded" : ""}`}>

          {/* File attachments */}
          {hasFiles && (
            <div className="file-previews">
              {files.map((f, i) => (
                <div key={i} style={{ position: "relative" }}>
                  {previews[i] ? (
                    <div style={{ position: "relative" }}>
                      <img
                        src={previews[i]} alt={f.name}
                        style={{ width: 72, height: 72, objectFit: "cover", borderRadius: 10, display: "block", border: "1px solid rgba(255,255,255,0.08)" }}
                      />
                      <button
                        onClick={() => removeFile(i)}
                        style={{
                          position: "absolute", top: -5, right: -5,
                          width: 18, height: 18, borderRadius: "50%",
                          background: "#2a2a2e", border: "1px solid rgba(255,255,255,0.12)",
                          color: "#aaa", fontSize: 11, cursor: "pointer",
                          display: "flex", alignItems: "center", justifyContent: "center",
                        }}
                      >×</button>
                    </div>
                  ) : (
                    <div className="file-chip">
                      <span>{fileIcon(f)}</span>
                      <span style={{ maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</span>
                      <button onClick={() => removeFile(i)} style={{ background: "none", border: "none", color: "rgba(255,255,255,0.35)", cursor: "pointer", fontSize: 14, lineHeight: 1 }}>×</button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Main input row */}
          <div className="input-row">
            {/* Attach */}
            <button
              className="btn-attach"
              onClick={() => fileRef.current?.click()}
              disabled={disabled}
              title="Attach files"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} style={{ width: 18, height: 18 }}>
                <line x1="12" y1="5" x2="12" y2="19" strokeLinecap="round" />
                <line x1="5" y1="12" x2="19" y2="12" strokeLinecap="round" />
              </svg>
            </button>
            <input ref={fileRef} type="file" multiple accept="image/*,.pdf,audio/*" style={{ display: "none" }} onChange={e => addFiles(e.target.files)} />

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
                <svg viewBox="0 0 24 24" style={{ width: 12, height: 12 }} fill="currentColor">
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
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.2} style={{ width: 15, height: 15 }}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M12 5l7 7-7 7" />
                </svg>
              </button>
            )}
          </div>
        </div>

        <p className="footer-hint">Powered by AgentSmith AI</p>
        <p className="footer-hint-sub">Text • Images • PDFs • Audio</p>
      </div>
    </div>
  );
}
