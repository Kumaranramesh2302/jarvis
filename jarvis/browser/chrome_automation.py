"""Stage 149/171: Robust Chrome Discovery, Window Activation & Safe Browser Controller."""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import winreg
from ctypes import wintypes
from pathlib import Path
from typing import Any, Dict, List, Optional


def discover_chrome_executable() -> Optional[str]:
    """Discover chrome.exe via Windows Registry, standard paths, user AppData, and PATH."""
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for subkey in (
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe",
        ):
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "")
                    if val and Path(val).is_file():
                        return str(Path(val))
            except OSError:
                continue

    local_app = os.environ.get("LOCALAPPDATA", "")
    for candidate in (
        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
        Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
        Path(local_app) / "Google" / "Chrome" / "Application" / "chrome.exe" if local_app else None,
    ):
        if candidate is not None and candidate.is_file():
            return str(candidate)

    return shutil.which("chrome")


def find_windows_by_title(substring: str) -> List[Dict[str, Any]]:
    """Find visible Windows top-level windows whose title contains substring."""
    matches: List[Dict[str, Any]] = []
    target = substring.lower()
    user32 = ctypes.windll.user32

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _enum(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value
        if target in title.lower():
            matches.append({"hwnd": int(hwnd), "title": title})
        return True

    user32.EnumWindows(WNDENUMPROC(_enum), 0)
    return matches


def is_interactive_desktop() -> Dict[str, Any]:
    """Check whether the current process is attached to an interactive Windows session."""
    sid = wintypes.DWORD(0)
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    hdesk = user32.OpenInputDesktop(0, False, 0x0001)  # DESKTOP_READOBJECTS
    has_input_desktop = bool(hdesk)
    if hdesk:
        user32.CloseDesktop(hdesk)
    return {
        "session_id": int(sid.value),
        "has_foreground_window": bool(hwnd),
        "has_input_desktop": has_input_desktop,
        "interactive_ready": bool(sid.value > 0 and has_input_desktop),
    }


def activate_window(hwnd: int) -> bool:
    """Restore (if minimized) and attempt to bring hwnd to foreground safely."""
    user32 = ctypes.windll.user32
    SW_RESTORE = 9
    user32.ShowWindow(hwnd, SW_RESTORE)
    return bool(user32.SetForegroundWindow(hwnd))


class SafeBrowserController:
    """Opens authorized URLs and manages Chrome safely without touching cookies/passwords."""

    def __init__(self) -> None:
        self.chrome_path = discover_chrome_executable()

    @staticmethod
    def validate_url(url: str) -> str:
        parsed = urllib.parse.urlparse(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"Unsafe or invalid URL: {url}")
        return url.strip()

    def build_search_url(self, query: str) -> str:
        return f"https://www.google.com/search?q={urllib.parse.quote_plus(query.strip())}"

    def open_chrome(
        self, url: Optional[str] = None, *, new_window: bool = False
    ) -> Dict[str, Any]:
        """Launch or activate Chrome explicitly; never silently substitute Edge."""
        if not self.chrome_path:
            return {
                "opened": False,
                "reason": "Google Chrome executable not found via registry, standard paths, or PATH.",
            }
        existing_windows = find_windows_by_title("Google Chrome")
        if url is None and not new_window and existing_windows:
            hw = existing_windows[0]["hwnd"]
            activated = activate_window(hw)
            return {
                "opened": True,
                "action": "activated_existing",
                "hwnd": hw,
                "title": existing_windows[0]["title"],
                "foreground_ok": activated,
            }
        args = [self.chrome_path]
        if new_window:
            args.append("--new-window")
        if url is not None:
            args.append(self.validate_url(url))
        proc = subprocess.Popen(args)
        return {
            "opened": True,
            "action": "launched_chrome",
            "pid": proc.pid,
            "chrome_path": self.chrome_path,
            "url": url,
        }

    def open_url(self, url: str) -> Dict[str, Any]:
        safe = self.validate_url(url)
        if self.chrome_path:
            res = self.open_chrome(url=safe)
            res["chrome_detected"] = True
            return res
        webbrowser.open(safe)
        return {"opened": True, "url": safe, "chrome_detected": False}

    def launch_chrome_cdp(
        self,
        url: str = "https://www.google.com",
        *,
        port: int = 9222,
        profile_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Launch Chrome with localhost-only CDP using an isolated automation profile."""
        if not self.chrome_path:
            return {"launched": False, "reason": "Google Chrome executable not found."}
        safe_url = self.validate_url(url)
        iso_dir = (profile_dir or Path("data/chrome_cdp_profile")).resolve()
        iso_dir.mkdir(parents=True, exist_ok=True)
        args = [
            self.chrome_path,
            "--remote-debugging-address=127.0.0.1",
            f"--remote-debugging-port={int(port)}",
            f"--user-data-dir={iso_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            safe_url,
        ]
        proc = subprocess.Popen(args)
        return {
            "launched": True,
            "pid": proc.pid,
            "port": int(port),
            "profile_dir": str(iso_dir),
            "url": safe_url,
            "localhost_only": True,
        }

    @staticmethod
    def probe_cdp_tabs(port: int = 9222, timeout: float = 1.5) -> Dict[str, Any]:
        """Probe localhost-only Chrome DevTools Protocol tab list if enabled."""
        url = f"http://127.0.0.1:{int(port)}/json/list"
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                tabs = json.loads(resp.read().decode("utf-8"))
                return {
                    "cdp_available": True,
                    "tab_count": len(tabs),
                    "tabs": [
                        {"title": t.get("title", ""), "url": t.get("url", "")}
                        for t in tabs[:10]
                    ],
                }
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            return {"cdp_available": False, "reason": str(exc), "tabs": []}
