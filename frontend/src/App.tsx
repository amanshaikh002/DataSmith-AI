import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { Sidebar } from "./components/Sidebar";
import { useSSEChat } from "./hooks/useSSEChat";

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();

  return (
    <div className="flex h-screen bg-base overflow-hidden">
      {/* Left sidebar */}
      <Sidebar />

      {/* Main area */}
      <div className="flex flex-col flex-1 relative overflow-hidden">
        {/* Purple ambient glow — only visible on empty state */}
        {!messages.length && <div className="glow-orb" />}

        {/* Chat messages */}
        <ChatWindow messages={messages} />

        {/* Input */}
        <InputArea onSubmit={submit} disabled={isLoading} />
      </div>
    </div>
  );
}
