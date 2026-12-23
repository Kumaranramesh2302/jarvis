@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE=C:\Users\subiksha.R\AppData\Local\Programs\Python\Python311\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python executable not found at: %PYTHON_EXE%
    pause
    exit /b 1
)

powershell -NoProfile -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %errorlevel% equ 0 (
    echo JARVIS 3D is already running on http://127.0.0.1:8000
    where msedge >nul 2>nul && start "" msedge --app=http://127.0.0.1:8000 --window-size=1280,760 || start "" http://127.0.0.1:8000
    exit /b 0
)

echo Starting JARVIS backend on port 8000...
start "JARVIS Backend" /min "%PYTHON_EXE%" "%~dp0main.py" --serve --port 8000

powershell -NoProfile -Command "$ok = $false; for ($i = 0; $i -lt 30; $i++) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { $ok = $true; break } } catch {}; Start-Sleep -Seconds 1 }; if (-not $ok) { exit 1 }"
if %errorlevel% neq 0 (
    echo [ERROR] JARVIS backend failed to become healthy within 30 seconds.
    pause
    exit /b 1
)

echo JARVIS 3D is healthy. Opening http://127.0.0.1:8000 ...
where msedge >nul 2>nul && start "" msedge --app=http://127.0.0.1:8000 --window-size=1280,760 || start "" http://127.0.0.1:8000
exit /b 0
