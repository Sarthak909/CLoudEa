import { useEffect, useRef } from "react"
import { getCurrentWindow } from "@tauri-apps/api/window"
import { AssistantHeader } from "../components/AssistantHeader"
import { ChatWindow } from "../components/ChatWindow"
import { ChatInput } from "../components/ChatInput"
import { useChatStore } from "../store/chatStore"
import { useAppStore } from "../store/appStore"
import { sendMessage, ChatError } from "../lib/api"
import type { Message } from "../types/chat"

// Grab the Tauri window handle once at module level.
// In the browser (dev preview) this will be undefined — that's fine.
let tauriWindow: Awaited<ReturnType<typeof getCurrentWindow>> | null = null
try {
  tauriWindow = getCurrentWindow()
} catch {
  // Running in browser (npm run dev) — window controls are no-ops
}

export default function Assistant() {
  const { addMessage, setTyping, setLoading, setError, isLoading, isTyping, messages } = useChatStore()
  const { backendOnline } = useAppStore()
  const welcomeSent = useRef(false)

  useEffect(() => {
    if (welcomeSent.current) return
    welcomeSent.current = true
    addMessage({ role: "assistant", content: "Hi! How can I help you today?" })
  }, []) // eslint-disable-line

  async function handleSend(content: string) {
    // Snapshot history before appending the new user turn.
    const history = messages.map((m: Message) => ({ role: m.role, content: m.content }))
    addMessage({ role: "user", content })
    setLoading(true)
    setTyping(true)
    try {
      const reply = await sendMessage(content, history)
      addMessage({ role: "assistant", content: reply })
    } catch (err) {
      setError(err instanceof ChatError ? err.message : "Something went wrong.")
    } finally {
      setLoading(false)
      setTyping(false)
    }
  }

  async function handleMinimize() {
    if (!tauriWindow) return
    try {
      await tauriWindow.minimize()
    } catch (e) {
      console.error("Minimize failed:", e)
    }
  }

  async function handleClose() {
    if (!tauriWindow) return
    try {
      // Tauri lib.rs intercepts CloseRequested and hides to tray instead.
      // Calling .close() triggers that Rust handler correctly.
      await tauriWindow.close()
    } catch (e) {
      console.error("Close failed:", e)
    }
  }

  return (
    <div className="scene">
      <div className="widget">
        <AssistantHeader
          isOnline={backendOnline}
          onMinimize={handleMinimize}
          onClose={handleClose}
        />
        <ChatWindow />
        <ChatInput onSend={handleSend} disabled={isLoading || isTyping} />
      </div>
    </div>
  )
}
