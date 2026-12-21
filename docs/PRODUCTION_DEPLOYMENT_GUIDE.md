# PRODUCTION DEPLOYMENT GUIDE — PROJECT JARVIS
1. Run `install.bat` (or `python -m venv .venv`).
2. Configure `.env` from `.env.example`.
3. Run `python main.py --doctor --offline` to verify `Overall: PASS`.
4. Start backend: `python main.py --serve --port 8000` (or CLI `python main.py`, Voice `python main.py --voice`).
