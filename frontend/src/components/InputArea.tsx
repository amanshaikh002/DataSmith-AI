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

  const handleSubmit = () => {
    if (disabled || (!query.trim() && !files.length)) return;
    onSubmit(query.trim(), files);
    setQuery("");
    setFiles([]);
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

  return (
    <div className="border-t border-gray-700 bg-gray-900 pb-safe">
      <FileChips files={files} onRemove={removeFile} />
      <div className="flex items-end gap-2 p-3">
        {/* File upload button */}
        <button
          onClick={() => fileRef.current?.click()}
          disabled={disabled}
          title="Attach files (Image, PDF, Audio)"
          className="flex-shrink-0 p-2 rounded-xl text-gray-400 hover:text-blue-400 hover:bg-gray-800 transition-colors disabled:opacity-40"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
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

        {/* Text input */}
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKey}
          disabled={disabled}
          rows={1}
          placeholder="Ask anything about your files…"
          className="flex-1 resize-none rounded-2xl bg-gray-800 border border-gray-700 focus:border-blue-500 focus:ring-1 focus:ring-blue-500 outline-none text-gray-100 placeholder-gray-500 px-4 py-2.5 text-sm transition-colors max-h-36 overflow-y-auto disabled:opacity-50"
          style={{ fieldSizing: "content" } as React.CSSProperties}
        />

        {/* Send button */}
        <button
          onClick={handleSubmit}
          disabled={disabled || (!query.trim() && !files.length)}
          className="flex-shrink-0 p-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 text-white transition-colors"
        >
          {disabled ? (
            <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
          ) : (
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          )}
        </button>
      </div>
    </div>
  );
}
