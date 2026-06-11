interface HeaderProps {
  isOnline: boolean | null
  onMinimize: () => void
  onClose: () => void
}

export function AssistantHeader({ isOnline, onMinimize, onClose }: HeaderProps) {
  const dotColor =
    isOnline === null ? "#ffbd2e" : isOnline ? "#30d158" : "#ff5f56"

  return (
    <div className="top-bar" data-tauri-drag-region>
      {/* macOS-style window controls */}
      <div className="ctrl-dots">
        <button
          className="ctrl-dot close"
          onClick={onClose}
          aria-label="Close"
          title="Close"
        />
        <button
          className="ctrl-dot minimize"
          onClick={onMinimize}
          aria-label="Minimize"
          title="Minimize"
        />
      </div>

      {/* Title */}
      <span className="top-bar-title" data-tauri-drag-region>
        Virtual EA
      </span>

      {/* Status dot */}
      <span
        className="top-bar-dot"
        title={isOnline === null ? "Connecting…" : isOnline ? "Online" : "Offline"}
        style={{
          background: dotColor,
          boxShadow: isOnline ? `0 0 5px ${dotColor}` : "none",
          transition: "background 0.4s ease",
        }}
      />

      {/* Mic button */}
      <button className="icon-btn" aria-label="Voice input" title="Voice input">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 1a4 4 0 0 1 4 4v6a4 4 0 0 1-8 0V5a4 4 0 0 1 4-4zm6 9a1 1 0 0 1 2 0A8 8 0 0 1 13 17.93V20h2a1 1 0 0 1 0 2H9a1 1 0 0 1 0-2h2v-2.07A8 8 0 0 1 4 10a1 1 0 0 1 2 0 6 6 0 0 0 12 0z" />
        </svg>
      </button>

      {/* Settings button */}
      <button className="icon-btn" aria-label="Settings" title="Settings">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="3" />
          <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
        </svg>
      </button>
    </div>
  )
}
