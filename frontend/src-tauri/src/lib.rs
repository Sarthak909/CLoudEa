use std::fs;
use std::os::windows::process::CommandExt;
use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::Duration;

use tauri::{
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    Manager, WindowEvent,
};
use tauri_plugin_autostart::MacosLauncher;
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};

const CREATE_NO_WINDOW: u32 = 0x08000000;

/// Shared process handles — both fields are optional because either process
/// may fail to start. Wrapped in Arc<Mutex> so threads and event handlers
/// can safely take ownership and call kill().
#[derive(Default)]
struct ChildProcesses {
    ollama:  Option<Child>,
    backend: Option<Child>,
}

type SharedChildren = Arc<Mutex<ChildProcesses>>;

fn kill_children(children: &SharedChildren) {
    if let Ok(mut procs) = children.lock() {
        if let Some(mut child) = procs.backend.take() {
            log::info!("Killing backend process (pid {})", child.id());
            let _ = child.kill();
        }
        if let Some(mut child) = procs.ollama.take() {
            log::info!("Killing ollama process (pid {})", child.id());
            let _ = child.kill();
        }
    }
}

fn data_dir() -> PathBuf {
    let base = std::env::var("APPDATA")
        .map(PathBuf::from)
        .unwrap_or_else(|_| PathBuf::from("."));
    let dir = base.join("VirtualEA");
    let _ = fs::create_dir_all(&dir);
    dir
}

fn find_ollama() -> PathBuf {
    if let Ok(local) = std::env::var("LOCALAPPDATA") {
        let p = PathBuf::from(local)
            .join("Programs")
            .join("Ollama")
            .join("ollama.exe");
        if p.exists() {
            return p;
        }
    }
    PathBuf::from("ollama")
}

fn find_backend(resource_dir: &PathBuf) -> Option<PathBuf> {
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            let p = dir.join("backend.exe");
            if p.exists() {
                log::info!("Backend found next to exe: {}", p.display());
                return Some(p);
            }
        }
    }
    let p = resource_dir.join("backend.exe");
    if p.exists() {
        log::info!("Backend found in resource_dir: {}", p.display());
        return Some(p);
    }
    log::error!(
        "backend.exe not found in exe dir or resource_dir ({})",
        resource_dir.display()
    );
    None
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(
            tauri_plugin_log::Builder::default()
                .level(log::LevelFilter::Info)
                .build(),
        )
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_autostart::init(MacosLauncher::LaunchAgent, Some(vec![])))
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .setup(|app| {
            let handle = app.handle().clone();

            // ── 0. Register autostart ─────────────────────────────────────
            use tauri_plugin_autostart::ManagerExt;
            match app.autolaunch().enable() {
                Ok(_)  => log::info!("Autostart enabled"),
                Err(e) => log::warn!("Autostart registration failed: {e}"),
            }

            // ── Shared child-process state ────────────────────────────────
            let children: SharedChildren = Arc::new(Mutex::new(ChildProcesses::default()));
            app.manage(children.clone());

            let resource_dir = app
                .path()
                .resource_dir()
                .unwrap_or_else(|_| PathBuf::from("."));
            let dd = data_dir();
            let ollama_path  = find_ollama();
            let backend_path = find_backend(&resource_dir);

            log::info!("resource_dir  : {}", resource_dir.display());
            log::info!("data_dir      : {}", dd.display());
            log::info!("ollama_path   : {}", ollama_path.display());
            log::info!(
                "backend_path  : {}",
                backend_path
                    .as_ref()
                    .map(|p| p.display().to_string())
                    .unwrap_or_else(|| "NOT FOUND".into())
            );

            // ── 1. Start Ollama ───────────────────────────────────────────
            {
                let children_ref = children.clone();
                thread::spawn(move || {
                    log::info!("Spawning ollama serve…");
                    match Command::new(&ollama_path)
                        .arg("serve")
                        .creation_flags(CREATE_NO_WINDOW)
                        .spawn()
                    {
                        Ok(child) => {
                            log::info!("Ollama started (pid {})", child.id());
                            if let Ok(mut procs) = children_ref.lock() {
                                procs.ollama = Some(child);
                            }
                        }
                        Err(e) => log::warn!("Ollama spawn failed (may already be running): {e}"),
                    }
                });
            }

            // ── 2. Start backend.exe ──────────────────────────────────────
            if let Some(bp) = backend_path {
                let log_path   = dd.join("backend.log");
                let children_ref = children.clone();
                thread::spawn(move || {
                    thread::sleep(Duration::from_millis(800));
                    match fs::File::create(&log_path) {
                        Ok(log_file) => {
                            let stderr_file = log_file.try_clone().unwrap();
                            match Command::new(&bp)
                                .stdout(log_file)
                                .stderr(stderr_file)
                                .creation_flags(CREATE_NO_WINDOW)
                                .spawn()
                            {
                                Ok(child) => {
                                    log::info!(
                                        "Backend started (pid {}). Log: {}",
                                        child.id(),
                                        log_path.display()
                                    );
                                    if let Ok(mut procs) = children_ref.lock() {
                                        procs.backend = Some(child);
                                    }
                                }
                                Err(e) => log::error!("Backend failed to start: {e}"),
                            }
                        }
                        Err(e) => log::error!("Could not create backend log file: {e}"),
                    }
                });
            }

            // ── 3. System tray ────────────────────────────────────────────
            let quit_i = MenuItem::with_id(app, "quit", "Quit Virtual EA", true, None::<&str>)?;
            let show_i = MenuItem::with_id(app, "show", "Open Virtual EA",  true, None::<&str>)?;
            let menu   = Menu::with_items(app, &[&show_i, &quit_i])?;

            TrayIconBuilder::new()
                .icon(app.default_window_icon().unwrap().clone())
                .tooltip("Virtual EA")
                .menu(&menu)
                .on_menu_event(move |app, event| match event.id.as_ref() {
                    "quit" => {
                        // Kill children before exiting so no zombie processes remain.
                        if let Some(state) = app.try_state::<SharedChildren>() {
                            kill_children(&state);
                        }
                        app.exit(0);
                    }
                    "show" => {
                        if let Some(w) = app.get_webview_window("main") {
                            let _ = w.show();
                            let _ = w.unminimize();
                            let _ = w.set_focus();
                        }
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        let app = tray.app_handle();
                        if let Some(w) = app.get_webview_window("main") {
                            let _ = w.show();
                            let _ = w.unminimize();
                            let _ = w.set_focus();
                        }
                    }
                })
                .build(app)?;

            // ── 4. Ctrl+Alt+A global shortcut ─────────────────────────────
            let shortcut = Shortcut::new(Some(Modifiers::ALT | Modifiers::CONTROL), Code::KeyA);
            match app.global_shortcut().on_shortcut(
                shortcut,
                move |_app, _shortcut, event| {
                    if event.state() == ShortcutState::Pressed {
                        if let Some(w) = handle.get_webview_window("main") {
                            let _ = w.show();
                            let _ = w.unminimize();
                            let _ = w.set_focus();
                        }
                    }
                },
            ) {
                Ok(_)  => log::info!("Ctrl+Alt+A registered"),
                Err(e) => log::warn!("Could not register Ctrl+Alt+A: {e}"),
            }

            Ok(())
        })
        // ── 5. Hide to tray on close; kill children on actual exit ────────
        .on_window_event(|window, event| match event {
            WindowEvent::CloseRequested { api, .. } => {
                api.prevent_close();
                let _ = window.hide();
            }
            WindowEvent::Destroyed => {
                if let Some(state) = window.app_handle().try_state::<SharedChildren>() {
                    kill_children(&state);
                }
            }
            _ => {}
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
