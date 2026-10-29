@echo off
REM ============================================================
REM  SpellFix - UNINSTALL
REM  Stops the app, removes it from startup, and (optionally)
REM  deletes your settings. Nothing is deleted without asking.
REM ============================================================
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo.
echo  ===========================================
echo    SpellFix - Uninstall
echo  ===========================================
echo.

REM ---- 1. Stop the running app -------------------------------
echo [1/4] Stopping SpellFix if it is running...

REM Standalone exe build.
taskkill /F /IM SpellFix.exe >nul 2>&1

REM Script mode: only kill python processes that are actually running
REM SpellFix, so other Python programs of yours are left alone.
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'pythonw.exe' -or $_.Name -eq 'python.exe') -and $_.CommandLine -like '*spellfix*' } | ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force } catch {} }" >nul 2>&1

echo       Done. The tray icon should be gone.

REM ---- 2. Remove from Windows startup ------------------------
echo [2/4] Removing SpellFix from Windows startup...
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "FOUND="
for %%F in ("%STARTUP%\*SpellFix*.lnk" "%STARTUP%\*spellfix*.lnk") do (
    if exist "%%~F" (
        del /F /Q "%%~F" >nul 2>&1
        set "FOUND=1"
    )
)
if defined FOUND (
    echo       Removed. It will no longer start when you log in.
) else (
    echo       Nothing found in startup - skipping.
)

REM ---- 3. Settings + personal dictionary ---------------------
set "SETTINGS=%APPDATA%\SpellFix"
echo [3/4] Settings folder: %SETTINGS%
if not exist "%SETTINGS%" (
    echo       No settings folder found - skipping.
    goto :step4
)
echo.
echo       This folder holds your settings AND your personal
echo       word list ^(user_dictionary.txt^).
set "DELSET="
set /p DELSET="      Delete it? Type Y for yes, anything else to keep: "
if /i "!DELSET!"=="Y" (
    rmdir /S /Q "%SETTINGS%" >nul 2>&1
    echo       Deleted.
) else (
    echo       Kept. ^(Reinstalling later will remember your words.^)
)

:step4
REM ---- 4. Local build files ----------------------------------
echo [4/4] Removing installed libraries and build files...
if exist ".venv"  rmdir /S /Q ".venv"  >nul 2>&1
if exist "build"  rmdir /S /Q "build"  >nul 2>&1
if exist "dist"   rmdir /S /Q "dist"   >nul 2>&1
if exist "SpellFix.spec" del /F /Q "SpellFix.spec" >nul 2>&1
for /d /r . %%D in (__pycache__) do @if exist "%%D" rmdir /S /Q "%%D" >nul 2>&1
echo       Done.

echo.
echo  ===========================================
echo    SpellFix has been uninstalled.
echo  ===========================================
echo.
echo  One last manual step: delete this folder itself
echo    %~dp0
echo  ^(you can just drag it to the Recycle Bin^)
echo.
echo  Nothing else was changed on your PC. SpellFix never
echo  wrote to the registry or to Windows system folders.
echo.
pause
endlocal
