import { Message } from "../hooks/useSSEChat";

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: Message[];
  messageCount: number;
  version: number; // For future migrations
}

const STORAGE_KEY = "infera_ai_chats";
const CURRENT_CHAT_KEY = "infera_current_conversation";
const STORAGE_VERSION = 1;

export const storage = {
  // Get all conversations, sorted by updatedAt (newest first), deduplicated
  getConversations(): Conversation[] {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      if (!data) return [];
      const parsed = JSON.parse(data);
      let conversations = Array.isArray(parsed) ? parsed : [];
      
      // Deduplicate by ID (keep last occurrence)
      const seen = new Set<string>();
      conversations = conversations.reverse().filter(conv => {
        if (seen.has(conv.id)) return false;
        seen.add(conv.id);
        return true;
      }).reverse();
      
      // Sort by updatedAt descending (newest first)
      return conversations.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    } catch (err) {
      console.error("Failed to load conversations:", err);
      return [];
    }
  },

  // Save all conversations with deduplication
  saveConversations(conversations: Conversation[]): void {
    try {
      // Deduplicate by ID
      const seen = new Set<string>();
      const unique = conversations.filter(conv => {
        if (seen.has(conv.id)) return false;
        seen.add(conv.id);
        return true;
      });
      
      // Update messageCount and version for each conversation
      const updated = unique.map(conv => ({
        ...conv,
        messageCount: conv.messages?.length || 0,
        version: conv.version || STORAGE_VERSION,
      }));
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
    } catch (err) {
      if (err instanceof Error && err.name === 'QuotaExceededError') {
        console.error("localStorage quota exceeded:", err);
        // Clean up old conversations to free space
        const cleaned = conversations.slice(0, 25); // Keep only 25 most recent
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(cleaned));
        } catch (innerErr) {
          console.error("Failed to cleanup storage:", innerErr);
        }
      } else {
        console.error("Failed to save conversations:", err);
      }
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
    
    // Ensure required fields
    const updated: Conversation = {
      ...conversation,
      messageCount: conversation.messages?.length || 0,
      version: conversation.version || STORAGE_VERSION,
      updatedAt: conversation.updatedAt || Date.now(),
      createdAt: conversation.createdAt || Date.now(),
    };
    
    if (existingIndex >= 0) {
      // Replace existing
      conversations[existingIndex] = updated;
    } else {
      // Add new
      conversations.unshift(updated);
    }
    
    // Keep only last 50 conversations to prevent storage overflow
    if (conversations.length > 50) {
      conversations.splice(50);
    }
    
    // Deduplicate before saving
    const seen = new Set<string>();
    const unique = conversations.filter(conv => {
      if (seen.has(conv.id)) return false;
      seen.add(conv.id);
      return true;
    });
    
    this.saveConversations(unique);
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
    const words = message.trim().split(/\s+/).slice(0, 5);
    if (words.length === 0) return "New Chat";
    const title = words.join(" ").replace(/[.,!?;:]$/, "");
    return title.length > 50 ? title.substring(0, 47) + "..." : title;
  },

  // Check if a conversation has messages
  hasMessages(id: string): boolean {
    const conv = this.getConversation(id);
    return (conv?.messages?.length || 0) > 0;
  },

  // Get message count for a conversation
  getMessageCount(id: string): number {
    const conv = this.getConversation(id);
    return conv?.messages?.length || 0;
  }
};
