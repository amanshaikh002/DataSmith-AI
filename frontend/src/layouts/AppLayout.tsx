import { Outlet } from "react-router-dom";
import { Sidebar } from "../components/Sidebar";
import { useState, useEffect } from "react";

type BackendStatus = "online" | "connecting" | "offline";

export function AppLayout() {
  const [backendStatus, setBackendStatus] = useState<BackendStatus>("connecting");

  useEffect(() => {
    const checkBackend = async () => {
      try {
        const res = await fetch("/api/health");
        if (res.ok) {
          setBackendStatus("online");
        } else {
          setBackendStatus("offline");
        }
      } catch {
        setBackendStatus("offline");
      }
    };

    checkBackend();
    // Check every 30 seconds
    const interval = setInterval(checkBackend, 30000);
    return () => clearInterval(interval);
  }, []);

  const getStatusColor = () => {
    switch (backendStatus) {
      case "online": return "bg-emerald-500";
      case "connecting": return "bg-yellow-500 animate-pulse";
      case "offline": return "bg-red-500";
    }
  };

  const getStatusText = () => {
    switch (backendStatus) {
      case "online": return "AI ONLINE";
      case "connecting": return "CONNECTING";
      case "offline": return "OFFLINE";
    }
  };

  return (
    <div className="app-root">
      <div className="center-glow" />
      <div className="app-layout">
        <Sidebar />
        <main className="main-workspace flex flex-col relative z-10">
          <header className="h-14 border-b border-infera-border flex items-center justify-between px-6 flex-shrink-0 bg-infera-bg/50 backdrop-blur-md">
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${getStatusColor()}`} />
              <span className="text-xs font-medium text-infera-textSecondary tracking-wide uppercase">{getStatusText()}</span>
            </div>
            <div className="flex items-center gap-4">
              <div className="w-7 h-7 rounded-full bg-gradient-to-tr from-infera-accent1 to-infera-accent3 flex items-center justify-center text-[11px] font-bold text-white shadow-sm">
                ME
              </div>
            </div>
          </header>
          <div className="flex-1 overflow-hidden relative">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
