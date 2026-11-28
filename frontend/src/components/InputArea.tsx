import { KeyboardEvent, useRef, useState, useEffect } from "react";
import { Plus, Send } from "lucide-react";
import { AttachmentCard } from "./AttachmentCard";

interface Props {
  onSubmit: (query: string, files: File[]) => void;
  disabled?: boolean;
  isEmpty?: boolean;
}

const FILE_PREVIEW_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp"];

export function InputArea({ onSubmit, disabled, isEmpty }: Props) {
  const [query, setQuery] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<Record<string, string>>({});
  const [isDragging, setIsDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const textRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textRef.current) {
      textRef.current.style.height = "auto";
      textRef.current.style.height = `${Math.min(textRef.current.scrollHeight, 200)}px`;
    }
  }, [query]);

  const handleSubmit = () => {
    if (disabled || (!query.trim() && !files.length)) return;
    onSubmit(query.trim(), files);
    setQuery("");
    setFiles([]);
    setPreviews({});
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
    setFiles(prev => {
      const existing = new Set(prev.map(f => f.name));
      return [...prev, ...arr.filter(f => !existing.has(f.name))];
    });
    arr.forEach(f => {
      if (FILE_PREVIEW_TYPES.includes(f.type)) {
        const reader = new FileReader();
        reader.onload = e => setPreviews(p => ({ ...p, [f.name]: e.target?.result as string }));
        reader.readAsDataURL(f);
      }
    });
  };

  const removeFile = (i: number) => {
    const target = files[i];
    setFiles(p => p.filter((_, idx) => idx !== i));
    if (target) {
      setPreviews(p => {
        const copy = { ...p };
        delete copy[target.name];
        return copy;
      });
    }
  };

  const canSend = !disabled && (!!query.trim() || !!files.length);
  const hasFiles = files.length > 0;

  // Drag and Drop handlers
  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    if (!disabled) setIsDragging(true);
  };
  const onDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };
  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (!disabled && e.dataTransfer.files) {
      addFiles(e.dataTransfer.files);
    }
  };

  return (
    <div 
      className={`w-full flex flex-col items-center pb-8 px-4 transition-all duration-500 ease-in-out ${isEmpty ? "mt-auto" : "pt-2"}`}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
    >
      <div className={`w-full relative transition-all duration-300 ${isEmpty ? "max-w-[720px]" : "max-w-[800px]"}`}>
        
        {/* Drag Overlay */}
        {isDragging && (
          <div className="absolute inset-0 z-50 rounded-2xl bg-infera-accent1/10 border-2 border-dashed border-infera-accent1 flex items-center justify-center backdrop-blur-sm pointer-events-none">
            <span className="text-infera-accent1 font-medium tracking-wide flex items-center gap-2">
              <Plus size={20} /> Drop your files here
            </span>
          </div>
        )}

        {/* Processing Indicator */}
        {disabled && (
          <div className="absolute -top-8 left-0 text-[13px] text-infera-textSecondary flex items-center gap-2 animate-pulse">
            <span className="w-4 h-4 rounded-full border-2 border-infera-accent2 border-t-transparent animate-spin" />
            Analyzing your request...
          </div>
        )}

        <div className={`bg-infera-card border border-infera-border shadow-2xl transition-all duration-300 ${hasFiles ? "rounded-2xl" : "rounded-3xl"}`}>
          
          {/* Attachments Area */}
          {hasFiles && (
            <div className="flex flex-wrap gap-2.5 p-3 pb-2.5 border-b border-infera-border/50">
              {files.map((f, i) => (
                <AttachmentCard
                  key={f.name}
                  file={f}
                  previewUrl={previews[f.name]}
                  status={disabled ? "processing" : "ready"}
                  onRemove={disabled ? undefined : () => removeFile(i)}
                />
              ))}
            </div>
          )}

          {/* Main Input Row */}
          <div className="flex items-end gap-2 p-2 relative">
            <button
              onClick={() => fileRef.current?.click()}
              disabled={disabled}
              className="p-3 text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-border rounded-full transition-colors flex-shrink-0 mb-1 ml-1"
              title="Attach files (Text, Image, Audio, PDF)"
            >
              <Plus size={22} />
            </button>
            <input 
              ref={fileRef} 
              type="file" 
              multiple 
              accept="image/*,.pdf,audio/*,.txt,.md,.csv,.json" 
              className="hidden" 
              onChange={e => addFiles(e.target.files)} 
            />

            <textarea
              ref={textRef}
              className="composer-textarea"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={handleKey}
              disabled={disabled}
              rows={1}
              placeholder="Ask anything..."
            />

            <button
              onClick={handleSubmit}
              disabled={!canSend}
              className={`p-2.5 rounded-full flex-shrink-0 mb-2 mr-2 transition-all duration-200 ${
                canSend 
                  ? "bg-infera-textPrimary text-infera-bg hover:bg-white scale-100" 
                  : "bg-infera-border text-infera-textSecondary opacity-50 scale-95"
              }`}
              title="Send"
            >
              <Send size={18} className={canSend ? "translate-x-[1px] translate-y-[-1px]" : ""} />
            </button>
          </div>
        </div>

        {/* Footer Hint */}
        <div className="flex justify-center mt-3 text-[11px] text-infera-textSecondary/70 gap-3 font-medium">
          <span>Powered by Infera AI</span>
          <span>•</span>
          <span>Text, Images, PDFs, Audio</span>
        </div>
      </div>
    </div>
  );
}
