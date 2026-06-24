import { KeyboardEvent, useRef, useState } from "react";
import { FileChips } from "./FileChips";

interface Props {
  onSubmit: (query: string, files: File[]) => void;
  disabled?: boolean;
}

export function InputArea({ onSubmit, disabled }: Props) {
  const [query, setQuery] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);
  const textRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    if (disabled || (!query.trim() && !files.length)) return;
    onSubmit(query.trim(), files);
    setQuery("");
    setFiles([]);
    if (textRef.current) textRef.current.style.height = "auto";
  };

  const handleKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    const arr = Array.from(incoming);
    setFiles((prev) => {
      const existing = new Set(prev.map((f) => f.name));
      return [...prev, ...arr.filter((f) => !existing.has(f.name))];
    });
  };

  const removeFile = (i: number) => setFiles((prev) => prev.filter((_, idx) => idx !== i));

  const autoResize = () => {
    if (textRef.current) {
      textRef.current.style.height = "auto";
      textRef.current.style.height = Math.min(textRef.current.scrollHeight, 140) + "px";
    }
  };

  const canSend = !disabled && (!!query.trim() || !!files.length);

  return (
    <div className="relative z-10 px-4 pb-5 pt-2 flex flex-col items-center">
      {/* File chips above input */}
      {files.length > 0 && (
        <div className="w-full max-w-2xl mb-2">
          <FileChips files={files} onRemove={removeFile} />
        </div>
      )}

      {/* Pill input container */}
      <div
        className={`
          w-full max-w-2xl flex items-end gap-2 rounded-2xl
          bg-input border transition-all duration-200
          ${disabled ? "border-border/40 opacity-70" : "border-border hover:border-purple-mid/50 focus-within:border-purple-mid/70 focus-within:shadow-[0_0_0_1px_rgba(139,92,246,0.2)]"}
          px-4 py-3
        `}
      >
        {/* Attach button */}
        <button
          onClick={() => fileRef.current?.click()}
          disabled={disabled}
          title="Attach files (Image · PDF · Audio)"
          className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sub hover:text-purple-light hover:bg-purple-glow/10 transition-all disabled:opacity-40 mb-0.5"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8}
              d="M12 4v16m8-8H4" />
          </svg>
        </button>

        <input
          ref={fileRef}
          type="file"
          multiple
          accept="image/*,.pdf,audio/*"
          className="hidden"
          onChange={(e) => addFiles(e.target.files)}
        />

        {/* Text area */}
        <textarea
          ref={textRef}
          value={query}
          onChange={(e) => { setQuery(e.target.value); autoResize(); }}
          onKeyDown={handleKey}
          disabled={disabled}
          rows={1}
          placeholder="Ask anything about your files…"
          className="flex-1 resize-none bg-transparent outline-none text-purple-faint placeholder-muted text-sm leading-relaxed disabled:opacity-50 py-0.5"
          style={{ minHeight: "24px", maxHeight: "140px" }}
        />

        {/* Send / loading button */}
        <button
          onClick={handleSubmit}
          disabled={!canSend}
          className={`
            flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center transition-all duration-200 mb-0.5
            ${canSend
              ? "bg-purple-mid hover:bg-purple-glow text-white shadow-[0_0_12px_rgba(139,92,246,0.4)]"
              : "bg-elevated text-muted cursor-not-allowed"}
          `}
        >
          {disabled ? (
            <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-20" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
              <path className="opacity-80" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
          ) : (
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          )}
        </button>
      </div>

      {/* Footer hint */}
      <p className="text-muted text-[11px] mt-2">
        Data-Smith AI · Groq llama-3.3-70b · Image · PDF · Audio
      </p>
    </div>
  );
}
