import { useEffect, useRef, useState } from "react"

interface ChatInputProps {
  onSend: (content: string) => void
  disabled: boolean
}

export function ChatInput({ onSend, disabled }: ChatInputProps) {
  const [value, setValue] = useState("")
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => { inputRef.current?.focus() }, [])
  useEffect(() => { if (!disabled) inputRef.current?.focus() }, [disabled])

  const canSend = value.trim().length > 0 && !disabled

  function handleSend() {
    if (!canSend) return
    onSend(value.trim())
    setValue("")
  }

  function handleKey(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  return (
    <div className="input-row">
      <div className="input-shell">
        <input
          ref={inputRef}
          id="chat-input"
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKey}
          disabled={disabled}
          placeholder={disabled ? "Thinking…" : "Ask anything..."}
          aria-label="Ask Virtual EA"
        />

        <button
          className={`send-btn ${canSend ? "active" : "idle"}`}
          onClick={handleSend}
          disabled={!canSend}
          aria-label={canSend ? "Send" : "Mic"}
          style={{ cursor: !canSend && disabled ? "default" : "pointer" }}
        >
          {canSend ? (
            /* Send arrow */
            <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor">
              <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
            </svg>
          ) : (
            /* Mic */
            <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 1a4 4 0 0 1 4 4v6a4 4 0 0 1-8 0V5a4 4 0 0 1 4-4zm6 9a1 1 0 0 1 2 0A8 8 0 0 1 13 17.93V20h2a1 1 0 0 1 0 2H9a1 1 0 0 1 0-2h2v-2.07A8 8 0 0 1 4 10a1 1 0 0 1 2 0 6 6 0 0 0 12 0z" />
            </svg>
          )}
        </button>
      </div>
    </div>
  )
}
