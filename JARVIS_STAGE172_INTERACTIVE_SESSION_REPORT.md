# JARVIS STAGE 172 — INTERACTIVE SESSION REPORT
- **Live Diagnostic (`is_interactive_desktop()`):** `{'session_id': 3, 'has_foreground_window': False, 'has_input_desktop': True, 'interactive_ready': True}`.
- **Root Cause:** Even in Session 3 with `has_input_desktop: True`, background subprocesses launched by the runner do not hold foreground window ownership (`has_foreground_window: False`), explaining why blind typing is refused.
- **No Windows Service Used:** GUI executor remains in the user's interactive session.
