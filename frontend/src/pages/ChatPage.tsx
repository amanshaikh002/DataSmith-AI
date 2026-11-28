import { ChatWindow } from "../components/ChatWindow";
import { InputArea } from "../components/InputArea";
import { useSSEChat } from "../hooks/useSSEChat";
import { useParams } from "react-router-dom";

export function ChatPage() {
  const { conversationId } = useParams<{ conversationId?: string }>();
  const { messages, isLoading, submit, startNewChat, loadConversation, renameConversation, deleteConversation } = useSSEChat(conversationId);
  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-col h-full w-full">
      <ChatWindow 
        messages={messages} 
        isLoading={isLoading} 
        onNewChat={startNewChat}
        onLoadConversation={loadConversation}
        onRenameConversation={renameConversation}
        onDeleteConversation={deleteConversation}
      />
      <InputArea onSubmit={submit} disabled={isLoading} isEmpty={isEmpty} />
    </div>
  );
}
