# JARVIS STAGE 153 — REAL WINDOWS ACTION EXECUTION REPORT

## 1. Root Cause
- `JarvisDesktopApp` ([`desktop_agent.py`](file:///d:/JARVIS/jarvis/desktop/desktop_agent.py)) sent user messages directly to `GeminiProvider` without invoking [`route_natural_command()`](file:///d:/JARVIS/jarvis/assistant/tool_router.py), so Gemini generated text promises without executing Windows actions.
- `WindowsControlAgent.ALLOWLISTED_APPS` ([`windows_control.py`](file:///d:/JARVIS/jarvis/os/windows_control.py)) did not yet include `chrome` or `edge`.

## 2. Files Changed
- [`jarvis/os/windows_control.py`](file:///d:/JARVIS/jarvis/os/windows_control.py): Added `chrome` and `edge` to `ALLOWLISTED_APPS`.
- [`jarvis/assistant/tool_router.py`](file:///d:/JARVIS/jarvis/assistant/tool_router.py): Added natural-language app-launch routing for `chrome`, `edge`, `notepad`, `calc`, and `explorer`.
- [`jarvis/desktop/desktop_agent.py`](file:///d:/JARVIS/jarvis/desktop/desktop_agent.py): Wired `PersonalAssistantCoordinator`, `PermissionManager`, and `route_natural_command()` into `JarvisDesktopApp`.

## 3. Verification Results
- `tests/test_permissions_and_router.py`: **1/1 passed (`OK`)**.
- Live Chrome Launch (`"Open the Chrome browser right now."`): `LIVE_CHROME_ROUTE` executed `launch_app('chrome')` and returned the real Chrome process PID.
