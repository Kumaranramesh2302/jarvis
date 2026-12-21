# JARVIS — FULL PC ACCESS CAPABILITY AUDIT & VERIFICATION REPORT

## 1. Capability Classification (Honest Status)
- **System Info (`WindowsControlAgent.get_system_stats`) — `LIVE VERIFIED`:** Returned `ram_used_percent: 87`, `ram_total_gb: 3.77`, `ram_avail_gb: 0.46`, `disk_c_free_gb: 103.61`.
- **Allowlisted App Launch (`WindowsControlAgent.launch_app`) — `IMPLEMENTED`:** Allowlists `notepad`, `calc`, `explorer`; blocks non-allowlisted apps (`cmd` -> `{'launched': False, 'reason': "App 'cmd' is not allowlisted."}`).
- **Approval-Gated File Deletion (`WindowsControlAgent.delete_file`) — `LIVE VERIFIED`:** Blocked without explicit approval (`{'deleted': False, 'reason': 'Explicit user approval required.'}`).
- **Browser Search & URL Guard (`SafeBrowserController`) — `LIVE VERIFIED`:** `CHROME_DETECTED: True`, `build_search_url('Python 3.11')` -> `https://www.google.com/search?q=Python+3.11`, unsafe `javascript:alert(1)` blocked with `ValueError`.
- **Reminders & Tasks (`PersonalAssistantCoordinator`) — `LIVE VERIFIED`:** Created reminder & task, persisted in SQLite across restart.
- **Window Switching, Screenshots, Mouse/Keyboard, Playwright DOM Clicks — `NOT VERIFIED / NOT IMPLEMENTED`:** Not exposed in `WindowsControlAgent` or `SafeBrowserController` (no arbitrary shell or UI-scraping bypasses).

## 2. Security & Isolation
- Arbitrary shell execution is not exposed.
- `JARVIS-PRODUCTION` Supabase and Q-Simutron remain completely isolated.
- `python -m unittest discover -s tests -q`: **259/259 passed (`OK`)**.
