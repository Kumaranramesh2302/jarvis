# KNOWN LIMITATIONS — JARVIS (STAGES 1–20)
- **Live Hardware**: Physical microphone (`sounddevice`), local Whisper (`faster-whisper`), acoustic wake-word (`openwakeword`), and live `tkinter` window rendering are **NOT TESTED** in headless automated runs (mocked/fallback paths verified).
- **External Accounts**: Real OAuth/Calendar/Email/Cloud LLM endpoints require user-provided credentials and were **NOT TESTED** against live external accounts.
- **Subprocess Isolation**: Controlled Python subprocesses strip secrets and enforce timeouts, but do not provide OS-level kernel sandboxing.
