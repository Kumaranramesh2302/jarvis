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

## Architecture

- `main.py` — CLI, `--doctor`, `--serve`, `--once`, `--voice` entry points
- `jarvis/core/` — `JarvisConfig`, `JarvisBrain`, `ConversationManager`, `LanguageAnalyzer`
- `jarvis/intelligence/` — `GeminiProvider`, `CloudProvider`, `LocalProvider`, `MockProvider`, `ModelRouter`
- `jarvis/assistant/` — `ActionExecutionEngine`, `PersonalAssistantCoordinator`, `route_natural_command`
- `jarvis/os/` — `WindowsControlAgent`, `gui_input.py` (Win32 `SendInput` & foreground verification)
- `jarvis/browser/` — `SafeBrowserController` (Chrome discovery, window activation, CDP probe)
- `jarvis/voice/` — `HandsFreeVoiceService` (silence-based VAD + Windows SAPI TTS)
- `jarvis/desktop/` — `JarvisDesktopApp` (`tkinter` holographic orb + dashboard)
- `jarvis/web/` — `app.html` & `companion.html`
- `jarvis/backend/` — `ThreadingHTTPServer` REST API, `AuthStore`, `SupabaseClient` (`JARVIS-PRODUCTION` isolated)
- `jarvis/integrations/` — `GoogleOAuthAdapter` (minimal read/draft scopes)
- `jarvis/autonomous/` — `AutonomousExecutionManager`, `AutonomousDevLoop`, `Stage141Orchestrator`, `AutonomousEngineeringEngine`
- `jarvis/security/` — `PermissionManager` (least-privilege 7-category permissions)
- `supabase/` — Database schemas & migrations
- `tests/` — Automated unit & integration test suite (**269/269 passing**)

---

## Setup & Installation

1. **Python:** Python 3.11+ on Windows 10/11.
2. **Optional Audio Dependencies** (for local mic capture & STT):
   ```powershell
   pip install sounddevice SpeechRecognition numpy
   ```
3. **Environment Configuration:** Copy `.env.example` to `.env` (never commit `.env`):
   ```env
   JARVIS_PROVIDER=gemini
   JARVIS_GEMINI_MODEL=gemini-3.5-flash-lite
   JARVIS_GEMINI_API_KEY=<your-google-ai-studio-key>
   ```

---

## Launchers

- **Native Desktop App:** Double-click `run_jarvis_desktop.bat` (or `python -m jarvis.desktop.desktop_agent`)
- **Web App (`http://127.0.0.1:8000`):** Double-click `run_jarvis_app.bat` (or `python main.py --serve --port 8000`)
- **Diagnostics:** `python main.py --doctor --offline`

---

## Testing

```powershell
python -B -m unittest discover -s tests -q
```
Last verified full run: **269/269 passed (`OK`)**.

---

## Security & Privacy

- API keys are stored only in gitignored `.env` and sent via `x-goog-api-key` headers.
- Least-privilege `PermissionManager` gates `application`, `file`, `browser`, `screen`, `input`, `voice`, and `system` actions.
- Destructive file deletion requires explicit user approval.
- Zero-cost Free Tier enforcement: `QuotaExceededError` hard-stops on HTTP `429` with no paid fallback.
