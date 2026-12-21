"""Stage 169: Lightweight Native Windows GUI Keyboard Input & Foreground Window Inspection.

Uses Win32 user32 APIs (ctypes) with zero external dependencies.
"""

from __future__ import annotations

import ctypes
import subprocess
import time
from ctypes import wintypes
from typing import Any, Dict

INPUT_KEYBOARD = 1
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUT_UNION)]


def get_active_window_title() -> str:
    """Return the title of the current Windows foreground window."""
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return ""
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def send_unicode_text(text: str) -> Dict[str, Any]:
    """Send Unicode characters to the currently focused Windows control via SendInput."""
    if not text:
        return {"typed": False, "chars_sent": 0, "reason": "Empty text."}
    user32 = ctypes.windll.user32
    inputs = []
    for ch in text:
        code = ord(ch)
        if code > 0xFFFF:
            continue
        down = _INPUT(type=INPUT_KEYBOARD)
        down.u.ki = _KEYBDINPUT(0, code, KEYEVENTF_UNICODE, 0, None)
        up = _INPUT(type=INPUT_KEYBOARD)
        up.u.ki = _KEYBDINPUT(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, None)
        inputs.extend([down, up])
    arr = (_INPUT * len(inputs))(*inputs)
    sent = user32.SendInput(len(arr), arr, ctypes.sizeof(_INPUT))
    return {
        "typed": sent == len(arr),
        "chars_sent": len(text),
        "events_sent": int(sent),
        "target_window": get_active_window_title(),
    }


def send_hotkey(vk_codes: list[int]) -> Dict[str, Any]:
    """Press and release a Win32 virtual-key combination (e.g. [0x12, 0x25] for Alt+Left)."""
    user32 = ctypes.windll.user32
    inputs = []
    for vk in vk_codes:
        ev = _INPUT(type=INPUT_KEYBOARD)
        ev.u.ki = _KEYBDINPUT(vk, 0, 0, 0, None)
        inputs.append(ev)
    for vk in reversed(vk_codes):
        ev = _INPUT(type=INPUT_KEYBOARD)
        ev.u.ki = _KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP, 0, None)
        inputs.append(ev)
    arr = (_INPUT * len(inputs))(*inputs)
    sent = user32.SendInput(len(arr), arr, ctypes.sizeof(_INPUT))
    return {"sent": sent == len(arr), "events_sent": int(sent), "target_window": get_active_window_title()}


def open_notepad_and_type(text: str, wait_s: float = 2.5) -> Dict[str, Any]:
    """Launch Notepad, attempt safe window activation, verify foreground focus, and type."""
    from jarvis.browser.chrome_automation import activate_window, find_windows_by_title

    proc = subprocess.Popen(["notepad.exe"])
    deadline = time.monotonic() + max(0.5, wait_s)
    title = ""
    while time.monotonic() < deadline:
        title = get_active_window_title()
        if "notepad" in title.lower():
            break
        wins = find_windows_by_title("Notepad")
        if wins:
            activate_window(wins[0]["hwnd"])
            title = get_active_window_title()
            if "notepad" in title.lower():
                break
        time.sleep(0.15)
    if "notepad" not in title.lower():
        return {
            "launched": True,
            "pid": proc.pid,
            "typed": False,
            "target_window": title,
            "reason": "Notepad did not gain foreground focus before timeout.",
        }
    res = send_unicode_text(text)
    res["launched"] = True
    res["pid"] = proc.pid
    return res
