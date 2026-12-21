# JARVIS STAGE 171 — REAL-WORLD ACCEPTANCE REPORT
- **Chrome Discovery & No-Edge-Fallback Launch:** **`LIVE VERIFIED`** (`7.25 ms`, `C:\Program Files\Google\Chrome\Application\chrome.exe`).
- **Window Activation & CDP Probe:** **`IMPLEMENTED`** (`probe_cdp_tabs` returned `cdp_available: False` without debug port `9222`).
- **Local Intent Latency:** **`LIVE VERIFIED`** (`3.41 ms`).
- **Full Regression Suite:** `python -B -m unittest discover -s tests -q` — **269/269 passed (`OK`)** in `49.763s`.
- **Remaining User Actions:** Test interactive Notepad typing, Chrome activation, and spoken commands directly in [`run_jarvis_desktop.bat`](file:///d:/JARVIS/run_jarvis_desktop.bat).
