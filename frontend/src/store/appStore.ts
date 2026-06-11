import { create } from "zustand"

interface AppState {
  backendOnline: boolean | null
  setBackendOnline: (v: boolean | null) => void
}

export const useAppStore = create<AppState>(set => ({
  backendOnline: null,        // null = "checking…"
  setBackendOnline: v => set({ backendOnline: v }),
}))
