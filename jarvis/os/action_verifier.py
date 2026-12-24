"""Stage 17: Closed-loop Desktop Action Verifier (ACT -> OBSERVE -> VERIFY).

Pure stdlib + Stage 10 action classification + Stage 16 ScreenContextTracker.
Zero new dependencies, zero sensitive typed-text logging, immediate STOP cancel.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Callable, List, Optional

from jarvis.proactive.context_monitor import classify_action_level

_PROTECTED_WINDOW_KEYWORDS = (
    "user account control",
    "windows security",
    "credential ui",
    "lockapp",
    "sign in to windows",
)


def is_protected_window_title(title: str) -> bool:
    low = (title or "").strip().lower()
    return any(k in low for k in _PROTECTED_WINDOW_KEYWORDS)


def validate_screen_coords(x: int, y: int, width: int, height: int) -> bool:
    return width > 0 and height > 0 and 0 <= int(x) < int(width) and 0 <= int(y) < int(height)


def validate_scroll_delta(delta: int, max_abs: int = 1200) -> bool:
    return delta != 0 and abs(int(delta)) <= int(max_abs)


@dataclass(frozen=True)
class VerifiedActionResult:
    ok: bool
    verified: bool
    action: str
    status: str  # "verified" | "unverified" | "approval_required" | "cancelled" | "blocked_protected" | "invalid_input" | "error"
    message: str
    before_title: str = ""
    after_title: str = ""


class DesktopActionVerifier:
    """Executes safe desktop actions with closed-loop verification and STOP cancellation."""

    def __init__(self, cancel_event: Optional[threading.Event] = None) -> None:
        self._cancel_event = cancel_event or threading.Event()
        self.audit_log: List[str] = []  # action + status only (never typed text/secrets)

    def cancel(self) -> None:
        self._cancel_event.set()

    def reset_cancel(self) -> None:
        self._cancel_event.clear()

    @property
    def is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def _record(self, action: str, status: str) -> None:
        self.audit_log.append(f"{action}:{status}")
        if len(self.audit_log) > 200:
            self.audit_log = self.audit_log[-200:]

    def execute_verified(
        self,
        action: str,
        executor: Callable[[], Any],
        observe_title: Callable[[], str],
        *,
        expected_title_contains: str = "",
        approved: bool = False,
        coords: Optional[tuple[int, int, int, int]] = None,
        scroll_delta: Optional[int] = None,
    ) -> VerifiedActionResult:
        """Run ACT -> OBSERVE -> VERIFY with Stage 10 safety, UAC guard, and STOP cancel."""
        if self.is_cancelled:
            self._record(action, "cancelled")
            return VerifiedActionResult(False, False, action, "cancelled", "Action cancelled by STOP.")

        level = classify_action_level(action)
        if level == "LEVEL_3_APPROVAL_REQUIRED" and not approved:
            self._record(action, "approval_required")
            return VerifiedActionResult(
                False,
                False,
                action,
                "approval_required",
                f"Action '{action}' requires explicit user approval before execution.",
            )

        if coords is not None and not validate_screen_coords(*coords):
            self._record(action, "invalid_input")
            return VerifiedActionResult(False, False, action, "invalid_input", "Click coordinates out of display bounds.")

        if scroll_delta is not None and not validate_scroll_delta(scroll_delta):
            self._record(action, "invalid_input")
            return VerifiedActionResult(False, False, action, "invalid_input", "Scroll delta is zero or exceeds safe limit.")

        before_title = (observe_title() or "").strip()
        if is_protected_window_title(before_title):
            self._record(action, "blocked_protected")
            return VerifiedActionResult(
                False,
                False,
                action,
                "blocked_protected",
                "Refused to interact with protected Windows security/UAC prompt.",
                before_title=before_title,
            )

        try:
            executor()
        except Exception as exc:
            self._record(action, "error")
            return VerifiedActionResult(
                False,
                False,
                action,
                "error",
                f"Action '{action}' failed: {type(exc).__name__}",
                before_title=before_title,
            )

        if self.is_cancelled:
            self._record(action, "cancelled")
            return VerifiedActionResult(False, False, action, "cancelled", "Cancelled immediately after execution.")

        after_title = (observe_title() or "").strip()
        if expected_title_contains:
            verified = expected_title_contains.lower() in after_title.lower()
        else:
            verified = True

        status = "verified" if verified else "unverified"
        self._record(action, status)
        msg = (
            f"Completed and verified '{action}'."
            if verified
            else f"Executed '{action}', but could not verify expected window '{expected_title_contains}'."
        )
        return VerifiedActionResult(True, verified, action, status, msg, before_title, after_title)
