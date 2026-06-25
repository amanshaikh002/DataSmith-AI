import { ChatWindow } from "./components/ChatWindow";
import { InputArea } from "./components/InputArea";
import { Sidebar } from "./components/Sidebar";
import { useSSEChat } from "./hooks/useSSEChat";

export default function App() {
  const { messages, isLoading, submit } = useSSEChat();
  const isEmpty = messages.length === 0;

  return (
    <div style={{ display: "flex", height: "100dvh", background: "#0d0d0d", overflow: "hidden" }}>
      <Sidebar />
      <div style={{ display: "flex", flexDirection: "column", flex: 1, minWidth: 0, position: "relative" }}>
        {/* Ambient glow on empty state */}
        {isEmpty && <div className="input-glow" />}

        <ChatWindow messages={messages} isLoading={isLoading} />
        <InputArea onSubmit={submit} disabled={isLoading} isEmpty={isEmpty} />
      </div>
    </div>
  );
}
