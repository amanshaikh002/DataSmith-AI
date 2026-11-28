import { FileText, Image as ImageIcon, Music, AlignLeft, Bot, GitMerge } from "lucide-react";

export function DashboardPage() {
  const capabilities = [
    {
      icon: <AlignLeft size={24} className="text-blue-400" />,
      title: "Text Intelligence",
      description: "Uses a large language model to understand, reason, and generate human-like text responses based on your queries."
    },
    {
      icon: <ImageIcon size={24} className="text-emerald-400" />,
      title: "Image Understanding",
      description: "Analyzes uploaded images to extract text, identify objects, and reason about visual content contextually."
    },
    {
      icon: <FileText size={24} className="text-red-400" />,
      title: "Document Intelligence",
      description: "Parses PDF documents, extracting text and structural information to retrieve relevant answers to user questions."
    },
    {
      icon: <Music size={24} className="text-indigo-400" />,
      title: "Audio Analysis",
      description: "Transcribes and processes audio files using Whisper models, enabling the agent to 'listen' and respond to voice inputs."
    },
    {
      icon: <Bot size={24} className="text-infera-accent2" />,
      title: "Agentic Workflows",
      description: "Autonomously classifies intent, plans steps, selects the appropriate tool, and executes complex tasks in a loop."
    },
    {
      icon: <GitMerge size={24} className="text-amber-400" />,
      title: "Tool Execution",
      description: "Dynamically routes requests to specific python tools (e.g., image_analyzer, audio_transcriber, rag_search) based on planning."
    }
  ];

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 custom-scrollbar">
      <div className="max-w-5xl mx-auto animate-[fadeIn_0.4s_ease-out]">
        
        {/* Header */}
        <div className="mb-8 md:mb-12">
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-infera-textPrimary mb-3">Multimodal Intelligence</h1>
          <p className="text-infera-textSecondary max-w-2xl leading-relaxed text-sm md:text-base">
            Infera AI is a powerful platform capable of processing diverse input types through an autonomous agentic pipeline. 
            Below are the core capabilities currently supported by the system.
          </p>
        </div>

        {/* Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6">
          {capabilities.map((cap, i) => (
            <div key={i} className="premium-card p-6 hover:-translate-y-1 transition-transform duration-300">
              <div className="w-12 h-12 rounded-xl bg-infera-bg2 border border-infera-border flex items-center justify-center mb-4">
                {cap.icon}
              </div>
              <h3 className="text-[15px] font-semibold tracking-wide mb-2 text-infera-textPrimary">{cap.title}</h3>
              <p className="text-[13px] text-infera-textSecondary leading-relaxed">{cap.description}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
