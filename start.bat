@echo off
title QR Pay Assistant Launcher
cd /d "%~dp0"

rem ============================================================
rem  Desktop OCR Pay Assistant - Launcher
rem  Usage:
rem    start.bat          normal start (windowless GUI + tray)
rem    start.bat debug    run with console (show errors)
rem ============================================================

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] virtual environment not found: venv\
    echo.
    echo Please initialize first:
    echo   python -m venv venv
    echo   venv\Scripts\pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

if "%~1"=="debug" goto :debug

echo [1/2] Checking dependencies...
set "PYTHONPATH="
"venv\Scripts\python.exe" -c "import PyQt5, paddleocr, requests" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] dependencies incomplete, please run:
    echo   venv\Scripts\pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

echo [2/2] Starting QR Pay Assistant...
start "" "venv\Scripts\pythonw.exe" main.py
echo.
echo Started! Window in taskbar, minimizes to tray on close.
timeout /t 3 >nul
exit /b 0

:debug
echo [DEBUG] running with console, errors will show here...
echo.
"venv\Scripts\python.exe" main.py
echo.
echo Program exited with code: %errorlevel%
echo.
pause
exit /b %errorlevel%
