@echo off
setlocal
echo === JARVIS Stage 7 Windows Installer ===
python --version >nul 2>&1
if errorlevel 1 (
    echo Python 3.11+ is required on PATH.
    exit /b 1
)
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python main.py --doctor --offline
echo Installation and offline diagnostics complete.
