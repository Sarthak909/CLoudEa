import type { Message } from "../types/chat"

interface MessageBubbleProps {
  message: Message
}

function formatTime(d: Date) {
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user"

  return (
    <div className={`msg-row ${isUser ? "user" : "ai"}`}>
      {/* Avatar */}
      <div className={`msg-avatar ${isUser ? "user-av" : "ai-av"}`}>
        {isUser ? "Y" : "E"}
      </div>

      {/* Bubble */}
      <div className={`bubble ${isUser ? "user" : "ai"}`}>
        {message.content}
      </div>

      {/* Timestamp */}
      <span className="msg-time">{formatTime(message.timestamp)}</span>
    </div>
  )
}
