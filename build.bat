@echo off
setlocal
set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "BINARIES=%FRONTEND%\src-tauri\binaries"
set "VENV_PY=%BACKEND%\.venv\Scripts\python.exe"

echo [1/3] Building Python backend with PyInstaller...
cd /d "%BACKEND%"
"%VENV_PY%" -m PyInstaller backend.spec --distpath "%BACKEND%\dist" --workpath "%BACKEND%\build" --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller failed.
    exit /b 1
)

echo [2/3] Copying backend binary to Tauri binaries folder...
if not exist "%BINARIES%" mkdir "%BINARIES%"

:: Tauri expects the sidecar named with the target triple suffix
for /f "tokens=*" %%i in ('rustc -vV ^| findstr /C:"host:"') do set RUST_HOST=%%i
set RUST_HOST=%RUST_HOST:host: =%
copy /Y "%BACKEND%\dist\backend.exe" "%BINARIES%\backend-%RUST_HOST%.exe"
if errorlevel 1 (
    echo ERROR: Failed to copy backend binary.
    exit /b 1
)
echo Copied to: %BINARIES%\backend-%RUST_HOST%.exe

echo [3/3] Building Tauri app...
cd /d "%FRONTEND%"
npm run tauri build
if errorlevel 1 (
    echo ERROR: Tauri build failed.
    exit /b 1
)

echo.
echo Build complete!
echo Installer is at: %FRONTEND%\src-tauri\target\release\bundle\
endlocal
