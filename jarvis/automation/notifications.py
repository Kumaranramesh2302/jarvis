"""Background desktop notification backends for JARVIS (Stage 6)."""

from __future__ import annotations

import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


class NotificationError(RuntimeError):
    """Raised when delivering a desktop notification fails."""


@dataclass(frozen=True)
class NotificationPayload:
    title: str
    message: str
    sound: bool = True


class BaseNotifier(ABC):
    """Abstract notification delivery backend."""

    @abstractmethod
    def send(self, payload: NotificationPayload) -> None:
        """Deliver a notification or raise NotificationError."""


class WindowsBalloonNotifier(BaseNotifier):
    """Offline Windows desktop notification via PowerShell NotifyIcon."""

    def send(self, payload: NotificationPayload) -> None:
        if sys.platform != "win32":
            return
        safe_title = payload.title.replace("'", "''")
        safe_msg = payload.message.replace("'", "''")
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$n = New-Object System.Windows.Forms.NotifyIcon; "
            "$n.Icon = [System.Drawing.SystemIcons]::Information; "
            "$n.Visible = $true; "
            f"$n.ShowBalloonTip(5000, '{safe_title}', '{safe_msg}', "
            "[System.Windows.Forms.ToolTipIcon]::Info); "
            "Start-Sleep -Milliseconds 200; $n.Dispose()"
        )
        try:
            subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", ps],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as exc:
            raise NotificationError(f"Failed to send Windows notification: {exc}") from exc


class MockNotifier(BaseNotifier):
    """In-memory notifier for automated testing."""

    def __init__(self, fail_next: bool = False) -> None:
        self.sent: List[NotificationPayload] = []
        self.fail_next = fail_next

    def send(self, payload: NotificationPayload) -> None:
        if self.fail_next:
            self.fail_next = False
            raise NotificationError("Simulated temporary notification failure.")
        self.sent.append(payload)
