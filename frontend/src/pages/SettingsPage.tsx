import { useState, useEffect } from "react";
import { Monitor, Cpu, Info, Shield, Moon, Sun, Monitor as MonitorIcon, Trash2, AlertTriangle } from "lucide-react";

type Section = "appearance" | "ai" | "privacy" | "about";

export function SettingsPage() {
  const [activeSection, setActiveSection] = useState<Section>("appearance");
  const [theme, setTheme] = useState<"dark" | "system">("dark");
  const [modelInfo, setModelInfo] = useState<{ model: string; provider: string } | null>(null);
  const [loadingModel, setLoadingModel] = useState(true);

  // Load theme from localStorage
  useEffect(() => {
    const saved = localStorage.getItem("infera_settings_theme");
    if (saved === "dark" || saved === "system") {
      setTheme(saved);
    }
  }, []);

  // Save theme to localStorage
  const handleThemeChange = (newTheme: "dark" | "system") => {
    setTheme(newTheme);
    localStorage.setItem("infera_settings_theme", newTheme);
    // Apply theme immediately
    if (newTheme === "dark") {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  };

  // Fetch actual model info from backend
  useEffect(() => {
    const fetchModelInfo = async () => {
      try {
        const res = await fetch("/api/health");
        if (res.ok) {
          const data = await res.json();
          setModelInfo({ model: data.model, provider: data.provider });
        }
      } catch (err) {
        console.error("Failed to fetch model info:", err);
      } finally {
        setLoadingModel(false);
      }
    };
    fetchModelInfo();
  }, []);

  // Data clearing functions
  const clearCurrentConversation = () => {
    localStorage.removeItem("infera_current_conversation");
    window.location.reload();
  };

  const clearChatHistory = () => {
    localStorage.removeItem("infera_ai_chats");
    window.location.reload();
  };

  const clearAllData = () => {
    if (confirm("This will clear all local data including settings and chat history. Continue?")) {
      localStorage.removeItem("infera_ai_chats");
      localStorage.removeItem("infera_current_conversation");
      localStorage.removeItem("infera_settings_theme");
      window.location.reload();
    }
  };

  const sections = [
    { icon: <Monitor size={16} />, label: "Appearance", id: "appearance" as Section },
    { icon: <Cpu size={16} />, label: "AI & Model", id: "ai" as Section },
    { icon: <Shield size={16} />, label: "Data & Privacy", id: "privacy" as Section },
    { icon: <Info size={16} />, label: "About", id: "about" as Section },
  ];

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8 custom-scrollbar">
      <div className="max-w-4xl mx-auto animate-[fadeIn_0.4s_ease-out]">
        
        <h1 className="text-xl md:text-2xl font-semibold tracking-tight text-infera-textPrimary mb-6 md:mb-8">Settings</h1>

        <div className="grid grid-cols-1 md:grid-cols-[240px_1fr] gap-6 md:gap-10">
          
          {/* Sidebar-like settings navigation */}
          <div className="flex flex-col gap-2">
            {sections.map((item) => (
              <button 
                key={item.id}
                onClick={() => setActiveSection(item.id)}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors ${
                  activeSection === item.id ? "bg-infera-accent1/10 text-infera-accent2" : "text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card"
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </div>

          {/* Settings Content */}
          <div className="flex flex-col gap-8">
            
            {activeSection === "appearance" && (
              <section className="flex flex-col gap-4">
                <h3 className="text-sm font-semibold tracking-wide text-infera-textPrimary uppercase">Appearance</h3>
                <div className="premium-card p-4 flex items-center justify-between">
                  <div className="flex flex-col">
                    <span className="text-[14px] font-medium text-infera-textPrimary">Theme</span>
                    <span className="text-[12px] text-infera-textSecondary">Select your preferred color scheme</span>
                  </div>
                  <div className="flex items-center bg-infera-bg border border-infera-border rounded-lg p-1">
                    <button 
                      onClick={() => handleThemeChange("dark")}
                      className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-[12px] font-medium transition-colors ${
                        theme === "dark" ? "bg-infera-card text-infera-textPrimary shadow-sm" : "text-infera-textSecondary hover:text-infera-textPrimary"
                      }`}
                    >
                      <Moon size={14} /> Dark
                    </button>
                    <button 
                      onClick={() => handleThemeChange("system")}
                      className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-[12px] font-medium transition-colors ${
                        theme === "system" ? "bg-infera-card text-infera-textPrimary shadow-sm" : "text-infera-textSecondary hover:text-infera-textPrimary"
                      }`}
                    >
                      <MonitorIcon size={14} /> System
                    </button>
                  </div>
                </div>
              </section>
            )}

            {activeSection === "ai" && (
              <section className="flex flex-col gap-4">
                <h3 className="text-sm font-semibold tracking-wide text-infera-textPrimary uppercase">AI Configuration</h3>
                <div className="premium-card p-4 flex flex-col gap-4">
                  <div className="flex items-center justify-between">
                    <div className="flex flex-col">
                      <span className="text-[14px] font-medium text-infera-textPrimary">Current Engine</span>
                      <span className="text-[12px] text-infera-textSecondary">Backend configured LLM</span>
                    </div>
                    {loadingModel ? (
                      <span className="text-[12px] text-infera-textSecondary animate-pulse">Loading...</span>
                    ) : modelInfo ? (
                      <div className="flex flex-col items-end gap-1">
                        <span className="text-[12px] font-mono text-infera-accent2 bg-infera-accent1/10 px-2 py-1 rounded capitalize">
                          {modelInfo.provider}
                        </span>
                        <span className="text-[11px] font-mono text-infera-textSecondary">
                          {modelInfo.model}
                        </span>
                      </div>
                    ) : (
                      <span className="text-[12px] text-infera-textSecondary">Unavailable</span>
                    )}
                  </div>
                  <div className="w-full h-px bg-infera-border/50" />
                  <div className="flex items-center justify-between">
                    <div className="flex flex-col">
                      <span className="text-[14px] font-medium text-infera-textPrimary">Agentic Pipeline</span>
                      <span className="text-[12px] text-infera-textSecondary">Automatic planning and tool selection</span>
                    </div>
                    <div className="w-8 h-4 rounded-full bg-emerald-500/20 flex items-center p-0.5 border border-emerald-500/30">
                      <div className="w-3 h-3 rounded-full bg-emerald-500 ml-auto" />
                    </div>
                  </div>
                  <div className="text-[11px] text-infera-textSecondary/70 mt-2">
                    The agentic pipeline is enabled by default and managed by the backend.
                  </div>
                </div>
              </section>
            )}

            {activeSection === "privacy" && (
              <section className="flex flex-col gap-4">
                <h3 className="text-sm font-semibold tracking-wide text-infera-textPrimary uppercase">Data & Privacy</h3>
                <div className="premium-card p-4 flex flex-col gap-4">
                  <div className="flex items-center justify-between">
                    <div className="flex flex-col">
                      <span className="text-[14px] font-medium text-infera-textPrimary">Clear Current Conversation</span>
                      <span className="text-[12px] text-infera-textSecondary">Remove the current chat from memory</span>
                    </div>
                    <button 
                      onClick={clearCurrentConversation}
                      className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-infera-bg border border-infera-border text-infera-textSecondary hover:text-infera-textPrimary hover:border-infera-textSecondary/30 text-[12px] font-medium transition-colors"
                    >
                      <Trash2 size={14} /> Clear
                    </button>
                  </div>
                  <div className="w-full h-px bg-infera-border/50" />
                  <div className="flex items-center justify-between">
                    <div className="flex flex-col">
                      <span className="text-[14px] font-medium text-infera-textPrimary">Clear Chat History</span>
                      <span className="text-[12px] text-infera-textSecondary">Delete all saved conversations</span>
                    </div>
                    <button 
                      onClick={clearChatHistory}
                      className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-infera-bg border border-infera-border text-infera-textSecondary hover:text-infera-textPrimary hover:border-infera-textSecondary/30 text-[12px] font-medium transition-colors"
                    >
                      <Trash2 size={14} /> Clear
                    </button>
                  </div>
                  <div className="w-full h-px bg-infera-border/50" />
                  <div className="flex items-center justify-between">
                    <div className="flex flex-col">
                      <span className="text-[14px] font-medium text-infera-textPrimary">Clear All Local Data</span>
                      <span className="text-[12px] text-infera-textSecondary">Reset application to default state</span>
                    </div>
                    <button 
                      onClick={clearAllData}
                      className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 hover:bg-red-500/20 text-[12px] font-medium transition-colors"
                    >
                      <AlertTriangle size={14} /> Reset
                    </button>
                  </div>
                </div>
              </section>
            )}

            {activeSection === "about" && (
              <section className="flex flex-col gap-4">
                <h3 className="text-sm font-semibold tracking-wide text-infera-textPrimary uppercase">About Infera AI</h3>
                <div className="premium-card p-5 flex flex-col items-center text-center gap-2 bg-gradient-to-b from-infera-card to-infera-bg2">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-infera-accent1 to-infera-accent3 flex items-center justify-center shadow-lg shadow-infera-accent1/20 mb-2">
                    <span className="text-white font-bold text-xl">I</span>
                  </div>
                  <h4 className="font-semibold tracking-wide">INFERA AI</h4>
                  <p className="text-[13px] text-infera-textSecondary max-w-sm">
                    Multimodal Agentic AI Platform
                  </p>
                  <div className="flex items-center gap-4 mt-4">
                    <span className="text-[11px] font-mono text-infera-textSecondary">Version 1.0.0</span>
                    <span className="w-1 h-1 rounded-full bg-infera-border" />
                    <span className="text-[11px] font-mono text-infera-textSecondary">Major Project</span>
                  </div>
                </div>
                
                <div className="premium-card p-4">
                  <h4 className="text-[13px] font-semibold text-infera-textPrimary mb-3">Technologies</h4>
                  <div className="flex flex-wrap gap-2">
                    {["React", "TypeScript", "FastAPI", "LangGraph", "TailwindCSS", "Lucide Icons"].map((tech) => (
                      <span key={tech} className="px-2 py-1 bg-infera-bg border border-infera-border rounded-md text-[11px] text-infera-textSecondary font-mono">
                        {tech}
                      </span>
                    ))}
                  </div>
                </div>
              </section>
            )}

          </div>
        </div>
      </div>
    </div>
  );
}
