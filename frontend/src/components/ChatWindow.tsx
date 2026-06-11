import { useEffect, useRef } from "react"
import { useChatStore } from "../store/chatStore"
import { MessageBubble } from "./MessageBubble"

export function ChatWindow() {
  const messages   = useChatStore((s) => s.messages)
  const isTyping   = useChatStore((s) => s.isTyping)
  const error      = useChatStore((s) => s.error)
  const clearError = useChatStore((s) => s.clearError)
  const bottomRef  = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, isTyping])

  return (
    <div role="log" aria-live="polite" className="chat-area">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}

      {isTyping && (
        <div className="msg-row ai">
          <div className="msg-avatar ai-av">E</div>
          <div className="typing-bubble">
            <span /><span /><span />
          </div>
        </div>
      )}

      {error && (
        <div className="error-toast">
          <span>⚠</span>
          <span>{error}</span>
          <button className="error-dismiss" onClick={clearError}>Dismiss</button>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
