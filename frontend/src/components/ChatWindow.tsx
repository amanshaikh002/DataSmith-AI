import { useEffect, useRef, useState } from "react";
import { Message as MsgType } from "../hooks/useSSEChat";
import { MessageBubble } from "./Message";
import { FileText, Image as ImageIcon, Music, AlignLeft, Sparkles, MoreVertical, Pencil, Trash2 } from "lucide-react";
import { storage } from "../utils/storage";

interface ChatWindowProps {
  messages: MsgType[];
  isLoading: boolean;
  onNewChat?: () => void;
  onLoadConversation?: (id: string) => void;
  onRenameConversation?: (newTitle: string) => void;
  onDeleteConversation?: (id: string) => void;
}

export function ChatWindow({ messages, isLoading, onNewChat, onLoadConversation, onRenameConversation, onDeleteConversation }: ChatWindowProps) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const [showChatMenu, setShowChatMenu] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState<string | null>(null);
  const [newTitle, setNewTitle] = useState("");
  const [conversations] = useState(() => storage.getConversations());
  
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  /* ── Empty / hero state ── */
  if (!messages.length) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-8 overflow-y-auto">
        <div className="max-w-3xl w-full flex flex-col items-center gap-12 slide-up">
          
          {/* Hero Header */}
          <div className="flex flex-col items-center text-center gap-3 md:gap-4">
            <div className="w-12 h-12 flex items-center justify-center bg-gradient-to-tr from-infera-accent1 to-infera-accent3 rounded-xl text-white font-bold text-xl mb-2 shadow-lg shadow-infera-accent1/20">
              I
            </div>
            <h1 className="text-3xl md:text-4xl font-semibold tracking-tight">INFERA AI</h1>
            <p className="text-base md:text-lg text-infera-textSecondary font-medium">One AI. Every Input. Smarter Results.</p>
            <p className="text-sm text-infera-textSecondary/80 max-w-md mt-2 leading-relaxed px-4">
              An intelligent multimodal agent that understands, reasons, retrieves, and executes tasks across text, images, documents, and audio.
            </p>
          </div>

          {/* Capability Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4 w-full">
            {[
              { icon: <AlignLeft size={20} className="text-blue-400" />, num: "01", title: "TEXT", desc: "Ask questions, summarize, analyze, and reason." },
              { icon: <ImageIcon size={20} className="text-emerald-400" />, num: "02", title: "IMAGE", desc: "Understand and analyze visual content." },
              { icon: <FileText size={20} className="text-red-400" />, num: "03", title: "DOCUMENT", desc: "Upload PDFs and retrieve meaningful information." },
              { icon: <Music size={20} className="text-indigo-400" />, num: "04", title: "AUDIO", desc: "Process and analyze audio content." },
            ].map((cap, i) => (
              <div key={i} className="premium-card p-5 flex flex-col gap-3 group relative overflow-hidden">
                <div className="absolute top-0 right-0 p-4 text-[10px] font-bold text-infera-textSecondary/30 group-hover:text-infera-textSecondary/50 transition-colors">
                  {cap.num}
                </div>
                <div className="w-10 h-10 rounded-lg bg-infera-bg border border-infera-border flex items-center justify-center group-hover:scale-110 transition-transform">
                  {cap.icon}
                </div>
                <h3 className="font-semibold text-sm tracking-wide">{cap.title}</h3>
                <p className="text-[12px] text-infera-textSecondary leading-relaxed">{cap.desc}</p>
              </div>
            ))}
          </div>

          {/* TRY INFERA Section */}
          <div className="w-full max-w-2xl">
            <div className="flex items-center gap-2 text-sm font-medium text-infera-textSecondary mb-4">
              <Sparkles size={16} className="text-infera-accent2" />
              TRY INFERA
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 md:gap-3">
              {[
                { label: "Summarize a document", prompt: "Summarize this document for me" },
                { label: "Analyze an image", prompt: "What do you see in this image?" },
                { label: "Ask a question", prompt: "What is machine learning?" },
                { label: "Analyze audio", prompt: "Transcribe and analyze this audio" },
              ].map((action, i) => (
                <button
                  key={i}
                  onClick={() => {
                    const textarea = document.querySelector('textarea') as HTMLTextAreaElement;
                    if (textarea) {
                      textarea.value = action.prompt;
                      textarea.dispatchEvent(new Event('input', { bubbles: true }));
                      textarea.focus();
                    }
                  }}
                  className="px-4 py-3 bg-infera-card border border-infera-border rounded-lg text-[13px] text-infera-textSecondary hover:text-infera-textPrimary hover:border-infera-accent1/50 hover:bg-infera-cardHover transition-all duration-200 text-left"
                >
                  {action.label}
                </button>
              ))}
            </div>
          </div>
          
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto custom-scrollbar scroll-smooth">
      <div className="max-w-[800px] mx-auto px-6 py-8 flex flex-col gap-6">
        {messages.map(m => <MessageBubble key={m.id} msg={m} />)}
        <div ref={bottomRef} className="h-4" />
      </div>
    </div>
  );
}
