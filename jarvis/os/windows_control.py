"""Stage 148: Permission-Controlled Windows System Control."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, Optional


ALLOWLISTED_APPS = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "explorer": "explorer.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
}


class WindowsControlAgent:
    """Secure, allowlisted Windows OS control with explicit approval for destructive ops."""

    def __init__(self, approval_gate: Optional[Callable[[str], bool]] = None) -> None:
        self.approval_gate = approval_gate or (lambda _op: False)

    def get_system_stats(self) -> Dict[str, Any]:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        disk = shutil.disk_usage("C:\\")
        return {
            "ram_used_percent": mem.dwMemoryLoad,
            "ram_total_gb": round(mem.ullTotalPhys / (1024**3), 2),
            "ram_avail_gb": round(mem.ullAvailPhys / (1024**3), 2),
            "disk_c_free_gb": round(disk.free / (1024**3), 2),
        }

    def launch_app(self, app_key: str) -> Dict[str, Any]:
        key = app_key.strip().lower()
        exe = ALLOWLISTED_APPS.get(key)
        if not exe:
            return {"launched": False, "reason": f"App '{app_key}' is not allowlisted."}
        if key == "chrome":
            from jarvis.browser.chrome_automation import discover_chrome_executable

            found = discover_chrome_executable()
            if not found:
                return {"launched": False, "reason": "Google Chrome executable not found."}
            exe = found
        proc = subprocess.Popen([exe])
        return {"launched": True, "app": app_key, "pid": proc.pid, "executable": exe}

    def open_folder(self, folder_path: Path) -> Dict[str, Any]:
        resolved = folder_path.resolve()
        if not resolved.is_dir():
            return {"opened": False, "reason": "Folder does not exist."}
        os.startfile(str(resolved))  # type: ignore[attr-defined]
        return {"opened": True, "path": str(resolved)}

    def delete_file(self, path: Path) -> Dict[str, Any]:
        if not self.approval_gate(f"Delete file {path}"):
            return {"deleted": False, "reason": "Explicit user approval required."}
        if path.is_file():
            path.unlink()
            return {"deleted": True}
        return {"deleted": False, "reason": "File not found."}

    def is_app_running(self, app_key: str) -> Dict[str, Any]:
        exe_full = ALLOWLISTED_APPS.get(app_key.strip().lower())
        if not exe_full:
            return {"running": False, "reason": f"App '{app_key}' is not allowlisted."}
        image_name = Path(exe_full).name
        proc = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image_name}", "/NH"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        running = image_name.lower() in (proc.stdout or "").lower()
        return {"app": app_key, "image": image_name, "running": running}

    def create_folder(self, folder_path: Path) -> Dict[str, Any]:
        resolved = folder_path.resolve()
        resolved.mkdir(parents=True, exist_ok=True)
        return {"created": resolved.is_dir(), "path": str(resolved)}

    def write_text_file(self, file_path: Path, content: str, append: bool = False) -> Dict[str, Any]:
        resolved = file_path.resolve()
        resolved.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with resolved.open(mode, encoding="utf-8") as f:
            f.write(content)
        return {"written": resolved.is_file(), "path": str(resolved), "bytes": resolved.stat().st_size}

    def read_text_file(self, file_path: Path) -> Dict[str, Any]:
        resolved = file_path.resolve()
        if not resolved.is_file():
            return {"read": False, "reason": "File not found."}
        return {"read": True, "path": str(resolved), "content": resolved.read_text(encoding="utf-8")}

    def search_files(self, root_dir: Path, pattern: str = "*", limit: int = 25) -> Dict[str, Any]:
        resolved = root_dir.resolve()
        if not resolved.is_dir():
            return {"found": 0, "files": [], "reason": "Directory not found."}
        matches = [str(p) for p in sorted(resolved.rglob(pattern)) if p.is_file()][: max(1, min(100, limit))]
        return {"found": len(matches), "files": matches}
