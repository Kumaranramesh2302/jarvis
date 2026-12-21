# JARVIS ACTION CAPABILITY MATRIX

| Capability | Status | Notes |
|---|---|---|
| Chrome / Edge / Notepad / Calc / Explorer launch | **LIVE VERIFIED** | Verified Chrome PID `10936` via `WindowsControlAgent.launch_app` |
| Running process check (`is_app_running`) | **LIVE VERIFIED** | Uses `tasklist` |
| System stats (RAM / Disk) | **LIVE VERIFIED** | Real Windows API (`GlobalMemoryStatusEx`, `disk_usage`) |
| Create folder / write / read / search files | **AUTOMATED TEST ONLY** | Verified in temp workspace (`tests/test_stage167_action_engine.py`) |
| Delete file (approval-gated) | **LIVE VERIFIED** | Blocked without explicit `approval_gate` |
| Google Search URL & Gemini web open | **LIVE VERIFIED** | `SafeBrowserController` |
| Reminders & Tasks (SQLite persistence) | **LIVE VERIFIED** | Verified across restarts |
| Multi-step English/Tamil/Tanglish commands | **AUTOMATED TEST ONLY** | Verified in `ActionExecutionEngine` |
| Playwright DOM clicks / form filling | **UNSUPPORTED** | Not installed/enabled |
| Google Drive / Docs / Sheets / Gmail / Calendar APIs | **BLOCKED** | Awaiting `data/google_client_secret.json` + OAuth consent |
| Full-duplex Gemini Live Audio | **BLOCKED** | `BIDI_MODELS: []` on Free Tier |
| Physical human voice & barge-in | **NOT VERIFIED** | Requires direct user speech test |
