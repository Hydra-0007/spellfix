@echo off
REM ==== SpellFix: build a single double-clickable SpellFix.exe ====
setlocal
cd /d "%~dp0"

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call ".venv\Scripts\activate.bat"

echo Installing build dependencies...
pip install -r requirements-dev.txt

echo.
echo Building SpellFix.exe ...
pyinstaller --noconfirm --onefile --windowed --name SpellFix ^
    --collect-data symspellpy ^
    --hidden-import pystray._win32 ^
    --hidden-import pynput.keyboard._win32 ^
    --hidden-import pynput.mouse._win32 ^
    main.py

echo.
echo ================================================================
echo Done!  Your app is here:  dist\SpellFix.exe
echo Double-click it to run. No Python needed on the target machine.
echo ================================================================
pause
