import { useState } from "react";
import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { useSSEChat } from "./hooks/useSSEChat";

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();
  const [dark] = useState(true); // dark-only for now; matches Gemini dark theme

  return (
    <div className={`${dark ? "dark" : ""} h-screen flex flex-col bg-gray-950 text-gray-100 antialiased`}>
      {/* Header */}
      <header className="flex items-center gap-2 px-4 py-3 border-b border-gray-800 bg-gray-950 sticky top-0 z-10">
        <span className="text-blue-400 text-lg font-bold">◆</span>
        <span className="font-semibold text-gray-100 tracking-tight">Data-Smith AI</span>
        <span className="ml-2 text-xs text-gray-500 bg-gray-800 rounded-full px-2 py-0.5">gemini-1.5-flash</span>
        <div className="ml-auto flex items-center gap-2 text-xs text-gray-500">
          <span className="hidden sm:block">Image · PDF · Audio · Text</span>
        </div>
      </header>

      {/* Chat area */}
      <ChatWindow messages={messages} />

      {/* Input */}
      <InputArea onSubmit={submit} disabled={isLoading} />
    </div>
  );
}
