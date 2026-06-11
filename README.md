# Virtual EA

A compact AI assistant desktop app built with **Tauri v2**, **React + TypeScript**, and a **FastAPI** Python backend powered by **Ollama** for fully local, offline inference.

The window renders as a floating, transparent **Apple Liquid Glass** widget — no title bar, no borders — blending into your desktop while staying out of the way.

---

## Features

- 🪟 **Frameless, transparent window** — Apple-style glassmorphism UI (blur, translucency, shine line)
- 🤖 **Local AI chat** — powered by Ollama; no cloud, no API keys required
- ⌨️ **Global hotkey `Ctrl+Alt+A`** — summons the window from anywhere on the desktop
- 🔄 **Autostart on login** — registers itself with Windows startup via the Tauri autostart plugin
- 🗂️ **System tray** — close the window to minimize to tray; right-click to quit or reopen
- 🚀 **Self-contained installer** — ships `backend.exe` (PyInstaller) inside the NSIS bundle; starts Ollama and the backend automatically on launch
- 📋 **Background logging** — backend stdout/stderr written to `%APPDATA%\VirtualEA\backend.log`
- 💬 **Typing indicator & error toasts** — polished chat UX with animated dots and dismissible error banners

---

## Tech Stack

| Layer | Technology |
|---|---|
| Desktop shell | Tauri v2 (Rust) |
| Frontend | React 19, TypeScript, Vite |
| Styling | Tailwind CSS v3 + Vanilla CSS (custom glass tokens) |
| State | Zustand |
| Backend | FastAPI, Uvicorn |
| AI inference | Ollama (local LLM) |
| DB | SQLite via SQLAlchemy + aiosqlite |
| Scheduling | APScheduler |
| Packaging | PyInstaller (backend) + NSIS installer (Tauri) |

---

## Requirements

### Dev machine (to build)

- [Node.js](https://nodejs.org) v18+
- [Rust](https://rustup.rs) (stable)
- Python 3.10+ with `pip`
- [Ollama](https://ollama.com) installed

### Target machine (to run the installer)

- Windows 10 / 11
- WebView2 (built into Windows 11; auto-installed on Windows 10)
- [Ollama](https://ollama.com) installed — the app starts it automatically

---

## Dev Setup

```bash
# 1. Install frontend dependencies
cd frontend
npm install

# 2. Set up the Python backend
cd ../backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

---

## Running in Dev Mode

```bash
cd frontend
npm run tauri dev
```

This starts Vite (hot-reload), the Rust dev build, and opens the app window.

Start Ollama and the backend separately in dev:

```bash
# Terminal 1
ollama serve

# Terminal 2
cd backend
.venv\Scripts\activate
python main.py
```

The frontend polls `GET /health` and shows a status dot in the header.

---

## Building the Installer

Run from the project root:

```bat
build.bat
```

This does three things:

1. **PyInstaller** — bundles `backend/` into a standalone `backend.exe` (no Python required on target)
2. **Copy** — places the binary at `frontend/src-tauri/binaries/backend-<target-triple>.exe`
3. **`tauri build`** — compiles the Rust shell and produces the NSIS installer

**Output:** `frontend/src-tauri/target/release/bundle/nsis/Virtual EA_x.x.x_x64-setup.exe`

---

## Project Structure

```
Virtual EA/
├── backend/                     # FastAPI application
│   ├── main.py                  # App entry point, lifespan, CORS, router registration
│   ├── config.py                # Pydantic settings (env vars)
│   ├── database.py              # SQLite init (aiosqlite + SQLAlchemy)
│   ├── routers/
│   │   ├── health.py            # GET /health
│   │   ├── chat.py              # POST /chat  → Ollama inference
│   │   ├── mail.py              # /mail routes
│   │   └── tasks.py             # /tasks routes
│   ├── services/
│   │   ├── ollama.py            # Ollama HTTP client
│   │   ├── scheduler.py         # APScheduler background jobs
│   │   └── event_log.py         # Event logging helpers
│   ├── models/                  # SQLAlchemy ORM models
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── utils/                   # Shared helpers
│   ├── backend.spec             # PyInstaller build spec
│   └── requirements.txt
│
├── frontend/                    # Tauri + React + Vite
│   ├── src/
│   │   ├── index.css            # Glass design tokens + all component styles
│   │   ├── App.tsx              # Root: health polling (mount, focus, 30 s interval)
│   │   ├── pages/
│   │   │   └── Assistant.tsx    # Main chat page (window controls, send handler)
│   │   ├── components/
│   │   │   ├── AssistantHeader.tsx   # Top bar (window dots, status dot, title)
│   │   │   ├── ChatWindow.tsx        # Scrollable message list + error toast
│   │   │   ├── ChatInput.tsx         # Pill input + send button
│   │   │   ├── MessageBubble.tsx     # User / AI bubble with avatar & timestamp
│   │   │   └── TypingIndicator.tsx   # Animated three-dot indicator
│   │   ├── store/
│   │   │   ├── appStore.ts      # Backend online state (Zustand)
│   │   │   └── chatStore.ts     # Messages, loading, typing, error (Zustand)
│   │   ├── lib/
│   │   │   └── api.ts           # Axios instance + sendMessage(), ChatError
│   │   └── types/               # Shared TypeScript types
│   └── src-tauri/
│       ├── src/lib.rs           # Startup: Ollama, backend.exe, tray, Ctrl+Alt+A, autostart
│       ├── tauri.conf.json      # Window config (500×320, transparent, no decorations)
│       ├── Cargo.toml           # Tauri plugins: log, shell, autostart, global-shortcut
│       ├── binaries/            # PyInstaller backend.exe (added by build.bat)
│       └── icons/
│
├── build.bat                    # Full build script (dev machine only)
├── database/                    # SQLite DB files (runtime)
├── docs/                        # Additional documentation
├── logs/                        # App-level log files
├── scripts/                     # Utility scripts
├── shared/                      # Shared assets / config
└── README.md
```

---

## Global Shortcut

**`Ctrl+Alt+A`** — shows and focuses the Virtual EA window from anywhere on the desktop.

Registered automatically at startup via `tauri-plugin-global-shortcut`. No configuration required.

---

## Autostart

The app registers itself with Windows startup via `tauri-plugin-autostart` on first launch. After a reboot, the Tauri process starts silently in the background — which means the global shortcut is always available without needing to open the app manually.

To disable autostart, right-click the tray icon and choose **Quit**, then unregister through Windows Task Manager → Startup Apps.

---

## Tray Behaviour

| Action | Result |
|---|---|
| Click window **×** | Hides to system tray (does **not** quit) |
| Left-click tray icon | Shows and focuses the window |
| Right-click → **Open Virtual EA** | Shows and focuses the window |
| Right-click → **Quit Virtual EA** | Terminates the process |

---

## Backend API

The FastAPI backend runs on `http://127.0.0.1:8000`.

| Method | Route | Description |
|---|---|---|
| `GET` | `/health` | Liveness check — returns `{"status":"ok"}` |
| `POST` | `/chat` | Send a message; returns the Ollama model reply |
| `*` | `/mail/*` | Mail-related routes |
| `*` | `/tasks/*` | Task management routes |

Interactive docs available at `http://127.0.0.1:8000/docs` when running in dev mode.

---

## Debugging

- **Backend log (packaged build):** `%APPDATA%\VirtualEA\backend.log`
- **Tauri log (packaged build):** `%APPDATA%\VirtualEA\logs\`
- **Dev mode:** backend prints directly to the terminal; Tauri logs to stdout

If the status dot in the header is **red/offline**, check that Ollama is running (`ollama serve`) and the backend started correctly.
