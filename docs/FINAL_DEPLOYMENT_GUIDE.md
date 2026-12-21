# FINAL DEPLOYMENT GUIDE — JARVIS
1. Copy `dist/jarvis-windows/` to target Windows 10/11 machine with Python 3.11+.
2. Run `install.bat` (creates `.venv`, installs `requirements.txt`, runs `python main.py --doctor --offline`).
3. Copy `.env.example` to `.env` and configure `JARVIS_PROVIDER` (`mock`, `local`, or `cloud`).
4. Launch via `run_jarvis.bat` (text) or `run_jarvis.bat --voice` (voice).
