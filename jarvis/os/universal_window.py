"""Stage 17 Remediation: Universal Windows Top-Level Application & Window Controller.

Pure stdlib ctypes Win32 APIs (EnumWindows, GetWindowTextW, ShowWindow, PostMessageW WM_CLOSE).
Zero hardcoded app allowlist, zero new dependencies, respects protected/UAC windows.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass
from typing import Dict, List, Optional

from jarvis.os.action_verifier import is_protected_window_title

WM_CLOSE = 0x0010
SW_MINIMIZE = 6
SW_MAXIMIZE = 3
SW_RESTORE = 9


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    pid: int
    title: str
    is_visible: bool
    is_foreground: bool


def get_running_applications() -> List[WindowInfo]:
    """Enumerate all visible top-level Windows applications with a non-empty title."""
    if sys.platform != "win32":
        return []
    user32 = ctypes.windll.user32
    fg_hwnd = int(user32.GetForegroundWindow() or 0)
    results: List[WindowInfo] = []

    enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _cb(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = int(user32.GetWindowTextLengthW(hwnd))
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title:
            return True
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        results.append(
            WindowInfo(
                hwnd=int(hwnd),
                pid=int(pid.value),
                title=title,
                is_visible=True,
                is_foreground=(int(hwnd) == fg_hwnd),
            )
        )
        return True

    user32.EnumWindows(enum_proc_type(_cb), 0)
    return results


def get_active_window() -> Optional[WindowInfo]:
    for win in get_running_applications():
        if win.is_foreground:
            return win
    return None


def find_windows(name: str, windows: Optional[List[WindowInfo]] = None) -> List[WindowInfo]:
    needle = (name or "").strip().lower()
    if not needle:
        return []
    pool = windows if windows is not None else get_running_applications()
    return [w for w in pool if needle in w.title.lower()]


def focus_application(name: str) -> Dict[str, object]:
    matches = find_windows(name)
    if not matches:
        return {"ok": False, "action": "focus", "reason": f"No running window matching '{name}'."}
    target = matches[0]
    if is_protected_window_title(target.title):
        return {"ok": False, "action": "focus", "reason": "Protected Windows security/UAC window."}
    if sys.platform == "win32":
        u32 = ctypes.windll.user32
        u32.ShowWindow(target.hwnd, SW_RESTORE)
        u32.SetForegroundWindow(target.hwnd)
    return {"ok": True, "action": "focus", "hwnd": target.hwnd, "title": target.title}


def close_application(name: str) -> Dict[str, object]:
    """Send graceful WM_CLOSE to an existing matching window (never launches a new instance)."""
    matches = find_windows(name)
    if not matches:
        return {"ok": False, "action": "close", "reason": f"No running window matching '{name}'."}
    target = matches[0]
    if is_protected_window_title(target.title):
        return {"ok": False, "action": "close", "reason": "Refused to close protected Windows security/UAC window."}
    if sys.platform == "win32":
        ctypes.windll.user32.PostMessageW(target.hwnd, WM_CLOSE, 0, 0)
    return {"ok": True, "action": "close", "hwnd": target.hwnd, "title": target.title}


def _show_window_action(name: str, cmd: int, label: str) -> Dict[str, object]:
    matches = find_windows(name)
    if not matches:
        return {"ok": False, "action": label, "reason": f"No running window matching '{name}'."}
    target = matches[0]
    if is_protected_window_title(target.title):
        return {"ok": False, "action": label, "reason": "Protected Windows security/UAC window."}
    if sys.platform == "win32":
        ctypes.windll.user32.ShowWindow(target.hwnd, cmd)
    return {"ok": True, "action": label, "hwnd": target.hwnd, "title": target.title}


def minimize_application(name: str) -> Dict[str, object]:
    return _show_window_action(name, SW_MINIMIZE, "minimize")


def maximize_application(name: str) -> Dict[str, object]:
    return _show_window_action(name, SW_MAXIMIZE, "maximize")


def restore_application(name: str) -> Dict[str, object]:
    return _show_window_action(name, SW_RESTORE, "restore")


def switch_application(name: str) -> Dict[str, object]:
    return focus_application(name)
