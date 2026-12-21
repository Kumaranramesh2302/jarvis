# JARVIS CHROME REPAIR REPORT

## Files & Functions Changed
- [`jarvis/assistant/action_engine.py`](file:///d:/JARVIS/jarvis/assistant/action_engine.py):
  - Added Tamil `thedu` support (`"Chrome open panni Python internship Chennai nu thedu."` -> `search_google`).
  - Added honest `dom_click_unsupported` for `"Search results-la first result open pannu."`.
  - Switched `launch_app('chrome')` to call `coordinator.browser.open_chrome()` (activates existing Chrome window when already open).
  - Skipped `tasklist` (`679.92 ms`) when `find_windows_by_title("Google Chrome")` (`0.70 ms`) already finds a visible window.
- [`jarvis/voice/hands_free.py`](file:///d:/JARVIS/jarvis/voice/hands_free.py):
  - Increased capture window from `3.5s` to `5.0s` so full Tanglish sentences are not chopped mid-utterance.
  - Cached `sr.Recognizer()` instance across loop iterations.

## After Timings (Measured)
- `"Jarvis, Chrome open panni internship in India nu search pannu."`: **`3.72 ms`**
- `"Chrome open pannu."`: **`0.08 ms`**
- `"Google-la internship in India search pannu."`: **`0.59 ms`**
- `"Chrome open panni Python internship Chennai nu thedu."`: **`0.07 ms`**
- `"Search results-la first result open pannu."`: **`0.07 ms`**
