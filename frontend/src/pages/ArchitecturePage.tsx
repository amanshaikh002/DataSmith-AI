import { ArrowDown } from "lucide-react";

export function ArchitecturePage() {
  const pipelineSteps = [
    { name: "USER INPUT", desc: "Text, Images, Audio, or PDFs uploaded via React UI" },
    { name: "EXTRACT INPUTS", desc: "OCR images, parse PDFs, transcribe audio using Whisper" },
    { name: "BUILD RAG INDEX", desc: "Chunk and index extracted texts into FAISS vector store" },
    { name: "DETECT INTENT", desc: "LLM classifies intent, checks ambiguity, generates tool plan" },
    { name: "PLAN TOOLS", desc: "Validate minimum viable tool sequence, estimate cost" },
    { name: "RAG RETRIEVE", desc: "Retrieve relevant chunks from vector index for context" },
    { name: "EXECUTE TOOLS", desc: "Run tools sequentially: summarize, sentiment, code analysis, etc." },
    { name: "SYNTHESIZE", desc: "LLM combines all results into final formatted response" },
    { name: "STREAM RESPONSE", desc: "Server-Sent Events (SSE) stream results to client" },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 custom-scrollbar">
      <div className="max-w-3xl mx-auto animate-[fadeIn_0.4s_ease-out]">
        
        <div className="mb-8 md:mb-10 text-center">
          <h1 className="text-xl md:text-2xl font-semibold tracking-tight text-infera-textPrimary mb-2">How Infera Works</h1>
          <p className="text-[13px] md:text-[14px] text-infera-textSecondary">
            Visualizing the Agentic AI Pipeline
          </p>
        </div>

        <div className="flex flex-col items-center">
          {pipelineSteps.map((step, i) => (
            <div key={i} className="flex flex-col items-center w-full">
              <div className="premium-card w-full max-w-md p-4 text-center group">
                <h3 className="text-[13px] font-bold tracking-widest text-infera-accent2 mb-1 group-hover:text-infera-accent3 transition-colors">
                  {step.name}
                </h3>
                <p className="text-[12px] text-infera-textSecondary">{step.desc}</p>
              </div>
              
              {i < pipelineSteps.length - 1 && (
                <div className="my-3 text-infera-border animate-pulse">
                  <ArrowDown size={20} />
                </div>
              )}
            </div>
          ))}
        </div>

      </div>
    </div>
  );
}
