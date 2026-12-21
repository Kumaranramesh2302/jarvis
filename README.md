# J.A.R.V.I.S — Personal AI Assistant

A modular, privacy-first Windows personal AI assistant powered by **Google Gemini** (`gemini-3.5-flash-lite`, Free Tier), **SQLite persistent memory**, **native Windows desktop & web interfaces**, **permission-gated PC/browser control**, and an **autonomous software engineering engine**.

---

## Features & Current Status

| Capability | Status | Details |
|---|---|---|
| **Gemini AI Brain** | Verified | `GeminiProvider` (`gemini-3.5-flash-lite`, Free Tier `$0.00`), `QuotaExceededError` hard stop on HTTP `429`, English / Tamil / Tanglish |
| **Native Desktop App** | Verified | `jarvis/desktop/desktop_agent.py` — RED × ELECTRIC BLUE holographic orb UI, expandable 7-tab dashboard, `~31 MB` idle RSS |
| **Web Application** | Verified | `jarvis/web/app.html` (`http://127.0.0.1:8000`) + `/companion` preview, Web Audio API pitch/volume reactivity |
| **Windows Control** | Verified | `WindowsControlAgent` — allowlisted Chrome/Edge/Notepad/Calc/Explorer launch, RAM/disk stats, approval-gated deletion |
| **Browser Automation** | Partially Verified | `SafeBrowserController` — Chrome registry discovery, existing-window activation, localhost CDP probe (`probe_cdp_tabs`), safe URL guard |
| **Personal Assistant** | Verified | `PersonalAssistantCoordinator` — SQLite reminders, tasks, and persistent memory across restarts |
| **Voice Pipeline** | Hardware Primitives Verified | `HandsFreeVoiceService` (`sounddevice` + `SpeechRecognition` + Windows SAPI TTS); live human speech & barge-in require interactive desktop test |
| **Google Workspace OAuth** | Pending Authorization | `GoogleOAuthAdapter` implemented; requires `data/google_client_secret.json` + OAuth consent |
| **Full-Duplex Live Audio** | Blocked | `BIDI_MODELS: []` on current Free Tier key |

---

## Setup & Installation

1. **Python:** Python 3.11+ on Windows 10/11.
2. **Optional Audio Dependencies:**
   ```powershell
   pip install sounddevice SpeechRecognition numpy
   ```
3. **Environment Configuration:** Copy `.env.example` to `.env` (never commit `.env`):
   ```env
   JARVIS_PROVIDER=gemini
   JARVIS_GEMINI_MODEL=gemini-3.5-flash-lite
   JARVIS_GEMINI_API_KEY=<your-google-ai-studio-key>
   ```

## Launchers

- **Native Desktop App:** `run_jarvis_desktop.bat`
- **Web App (`http://127.0.0.1:8000`):** `run_jarvis_app.bat`
- **Diagnostics:** `python main.py --doctor --offline`

## Testing

```powershell
python -B -m unittest discover -s tests -q
```
Last verified full run: **269/269 passed (`OK`)**.
