import { Message } from "../hooks/useSSEChat";

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: Message[];
}

const STORAGE_KEY = "infera_ai_chats";
const CURRENT_CHAT_KEY = "infera_current_conversation";

export const storage = {
  // Get all conversations
  getConversations(): Conversation[] {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      if (!data) return [];
      const parsed = JSON.parse(data);
      return Array.isArray(parsed) ? parsed : [];
    } catch (err) {
      console.error("Failed to load conversations:", err);
      return [];
    }
  },

  // Save all conversations
  saveConversations(conversations: Conversation[]): void {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
    } catch (err) {
      console.error("Failed to save conversations:", err);
    }
  },

  // Get a specific conversation by ID
  getConversation(id: string): Conversation | null {
    const conversations = this.getConversations();
    return conversations.find(c => c.id === id) || null;
  },

  // Save or update a conversation
  saveConversation(conversation: Conversation): void {
    const conversations = this.getConversations();
    const existingIndex = conversations.findIndex(c => c.id === conversation.id);
    
    if (existingIndex >= 0) {
      conversations[existingIndex] = conversation;
    } else {
      conversations.unshift(conversation);
    }
    
    // Keep only last 50 conversations to prevent storage overflow
    if (conversations.length > 50) {
      conversations.splice(50);
    }
    
    this.saveConversations(conversations);
  },

  // Delete a conversation
  deleteConversation(id: string): void {
    const conversations = this.getConversations().filter(c => c.id !== id);
    this.saveConversations(conversations);
  },

  // Rename a conversation
  renameConversation(id: string, newTitle: string): void {
    const conversations = this.getConversations();
    const conversation = conversations.find(c => c.id === id);
    if (conversation) {
      conversation.title = newTitle;
      conversation.updatedAt = Date.now();
      this.saveConversations(conversations);
    }
  },

  // Get current conversation ID
  getCurrentConversationId(): string | null {
    try {
      return localStorage.getItem(CURRENT_CHAT_KEY);
    } catch {
      return null;
    }
  },

  // Set current conversation ID
  setCurrentConversationId(id: string): void {
    try {
      localStorage.setItem(CURRENT_CHAT_KEY, id);
    } catch (err) {
      console.error("Failed to save current conversation ID:", err);
    }
  },

  // Clear current conversation ID
  clearCurrentConversationId(): void {
    try {
      localStorage.removeItem(CURRENT_CHAT_KEY);
    } catch (err) {
      console.error("Failed to clear current conversation ID:", err);
    }
  },

  // Generate a short title from the first user message
  generateTitle(message: string): string {
    const words = message.trim().split(/\s+/).slice(0, 4);
    if (words.length === 0) return "New Chat";
    return words.join(" ").replace(/[.,!?;:]$/, "");
  }
};
