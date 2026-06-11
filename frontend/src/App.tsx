import { useEffect } from "react"
import { api } from "./lib/api"
import { useAppStore } from "./store/appStore"
import Assistant from "./pages/Assistant"

async function checkHealth(set: (v: boolean | null) => void, retries = 30, delay = 1000) {
  for (let i = 0; i < retries; i++) {
    try {
      await api.get("/health")
      set(true)
      return
    } catch {
      if (i < retries - 1) await new Promise((r) => setTimeout(r, delay))
    }
  }
  set(false)
}

export default function App() {
  const { setBackendOnline } = useAppStore()

  // Initial health check on mount
  useEffect(() => {
    checkHealth(setBackendOnline)
  }, []) // eslint-disable-line

  // Re-check when window regains focus
  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === "visible") checkHealth(setBackendOnline, 5, 800)
    }
    document.addEventListener("visibilitychange", onVisible)
    return () => document.removeEventListener("visibilitychange", onVisible)
  }, []) // eslint-disable-line

  // Periodic ping every 30s
  useEffect(() => {
    const id = setInterval(async () => {
      try { await api.get("/health"); setBackendOnline(true) }
      catch { setBackendOnline(false) }
    }, 30_000)
    return () => clearInterval(id)
  }, []) // eslint-disable-line

  return <Assistant />
}
