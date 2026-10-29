@echo off
REM ============================================================
REM  SpellFix - INSTALL
REM  Sets up the app, makes it start automatically when you log
REM  in, and launches it now. Undo it all with uninstall.bat.
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo  ===========================================
echo    SpellFix - Install
echo  ===========================================
echo.

REM ---- 1. Python check ---------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python was not found.
    echo.
    echo  Install Python 3.9+ from:
    echo     https://www.python.org/downloads/windows/
    echo  During setup, TICK "Add python.exe to PATH".
    echo  Then run this file again.
    echo.
    pause
    exit /b 1
)

REM ---- 2. Environment + dependencies -------------------------
if not exist ".venv" (
    echo  [1/3] Creating a private environment ^(first time only^)...
    python -m venv .venv
    if errorlevel 1 (
        echo  ERROR: could not create the environment.
        pause
        exit /b 1
    )
) else (
    echo  [1/3] Environment already exists - reusing it.
)

call ".venv\Scripts\activate.bat"
echo  [2/3] Installing dependencies...
pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo  ERROR: dependency install failed.
    pause
    exit /b 1
)

REM ---- 3. Start-at-login shortcut ----------------------------
echo  [3/3] Adding SpellFix to Windows startup...
REM The folder is passed via an environment variable so paths with spaces
REM or odd characters can't break the PowerShell quoting.
set "SPELLFIX_DIR=%~dp0"
REM pythonw.exe runs it with NO console window at all.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$dir = $env:SPELLFIX_DIR.TrimEnd('\'); $ws = New-Object -ComObject WScript.Shell; $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Startup')) 'SpellFix.lnk')); $lnk.TargetPath = (Join-Path $dir '.venv\Scripts\pythonw.exe'); $lnk.Arguments = '-m spellfix'; $lnk.WorkingDirectory = $dir; $lnk.Description = 'SpellFix background spell checker'; $lnk.Save()"
if errorlevel 1 (
    echo        Could not create the shortcut automatically.
    echo        You can add one by hand: press Win+R, type
    echo        shell:startup, and drop a shortcut to run.bat there.
) else (
    echo        Done - it will start quietly every time you log in.
)

REM ---- Launch now --------------------------------------------
echo.
echo  Starting SpellFix now...
start "" ".venv\Scripts\pythonw.exe" -m spellfix

echo.
echo  ===========================================
echo    Installed!
echo  ===========================================
echo.
echo  Look for the green "A" icon near your clock.
echo.
echo    Pause / resume ........ Ctrl+Alt+P
echo    Accept a suggestion ... Ctrl+Alt+F8
echo    Undo an auto-fix ...... Ctrl+Alt+Z
echo    Change mode / quit .... right-click the tray icon
echo.
echo  To remove it later, run uninstall.bat
echo.
pause
endlocal
