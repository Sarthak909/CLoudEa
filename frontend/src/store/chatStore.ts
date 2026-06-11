import { create } from "zustand"
import type { Message, ChatState } from "../types/chat"

interface ChatActions {
  addMessage: (msg: Omit<Message, "id" | "timestamp">) => Message
  setTyping: (v: boolean) => void
  setLoading: (v: boolean) => void
  setError: (msg: string | null) => void
  clearError: () => void
}

export const useChatStore = create<ChatState & ChatActions>((set) => ({
  messages: [],
  isLoading: false,
  isTyping: false,
  error: null,

  addMessage: (msg) => {
    const full: Message = {
      ...msg,
      id: crypto.randomUUID(),
      timestamp: new Date(),
    }
    set((s) => ({ messages: [...s.messages, full], error: null }))
    return full
  },

  setTyping:  (v) => set({ isTyping: v }),
  setLoading: (v) => set({ isLoading: v }),
  setError:   (msg) => set({ error: msg, isTyping: false, isLoading: false }),
  clearError: () => set({ error: null }),
}))
