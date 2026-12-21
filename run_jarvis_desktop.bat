@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=C:\Users\subiksha.R\AppData\Local\Programs\Python\Python311\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not found at %PYTHON_EXE%
    pause
    exit /b 1
)
"%PYTHON_EXE%" -m jarvis.desktop.desktop_agent
