# JARVIS CHROME ROOT-CAUSE REPORT

## Measured Step Timings (Before Repair)
- `init_coordinator`: `16.66 ms`
- `ActionExecutionEngine.plan`: `2.29 ms` (target `< 200 ms`)
- `discover_chrome_executable`: `0.37 ms`
- `find_windows_by_title('Google Chrome')`: `0.70 ms`
- `is_app_running('chrome')` (`tasklist`): `679.92 ms`

## Root Causes Found
1. **3.5s fixed recording slice (`hands_free.py`):** Chopped full Tanglish sentences like `"Jarvis, Chrome open panni internship in India nu search pannu."`, causing garbled/failed STT or fallback into Gemini HTTP timeout retries (explaining multi-second / up-to-2-min delays on `3.77 GB` RAM).
2. **Synchronous `tasklist` (`679.92 ms`)**: Called on every search even when `find_windows_by_title` (`0.70 ms`) could confirm a visible Chrome window.
3. **Missing Tamil/Tanglish patterns**: `"nu thedu"` and `"Search results-la first result open pannu."` were unhandled.
4. **`launch_app('chrome')` path**: Did not reuse `open_chrome()` window activation when Chrome was already open.
5. **TTS cold spawn**: `powershell.exe` + `Add-Type System.Speech` adds startup overhead per reply on low RAM.
