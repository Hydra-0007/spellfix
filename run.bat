@echo off
REM ==== SpellFix: set up (first time) and run in the background ====
setlocal
cd /d "%~dp0"

if not exist ".venv" (
    echo Creating virtual environment ^(first run only^)...
    python -m venv .venv
    if errorlevel 1 (
        echo.
        echo ERROR: Could not create the virtual environment.
        echo Make sure Python 3.9+ is installed and on your PATH:
        echo    https://www.python.org/downloads/windows/
        echo Tick "Add python.exe to PATH" during install.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

echo Installing / updating dependencies...
pip install -r requirements.txt

echo.
echo Starting SpellFix in the background (look for the tray icon)...
start "" pythonw -m spellfix

echo.
echo SpellFix is running. You can close this window.
echo   - Pause/resume:  Ctrl+Alt+P   (or use the tray icon)
echo   - Undo last fix: Ctrl+Alt+Z
timeout /t 5 >nul
