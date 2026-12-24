"""Stage 17: Unified Desktop Operator integrating discovery, UIA, input, and verification.

Zero new dependencies, strict foreground verification, STOP cancellation,
protected/UAC blocking, and privacy-safe audit logging.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

from jarvis.os.action_verifier import (
    DesktopActionVerifier,
    VerifiedActionResult,
    is_protected_window_title,
)
from jarvis.os.ui_automation import UIControl, inspect_active_ui_controls
from jarvis.os.universal_window import close_application, focus_application, get_active_window


@dataclass(frozen=True)
class DesktopInspectResult:
    ok: bool
    app_name: str
    window_title: str
    controls: List[UIControl]
    reason: str = ""


class DesktopOperator:
    """Single safe entry point for universal Windows desktop interaction."""

    def __init__(
        self,
        verifier: Optional[DesktopActionVerifier] = None,
        title_observer: Optional[Callable[[], str]] = None,
        type_fn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.verifier = verifier or DesktopActionVerifier()
        self._observe_title = title_observer or (
            lambda: (get_active_window().title if get_active_window() else "")
        )
        self._type_fn = type_fn

    def cancel(self) -> None:
        self.verifier.cancel()

    def reset_cancel(self) -> None:
        self.verifier.reset_cancel()

    def focus_and_inspect(self, app_name: str) -> DesktopInspectResult:
        res = focus_application(app_name)
        if not res.get("ok"):
            return DesktopInspectResult(False, app_name, "", [], str(res.get("reason", "focus_failed")))
        title = str(res.get("title", ""))
        if is_protected_window_title(title):
            return DesktopInspectResult(False, app_name, title, [], "Protected Windows security/UAC window.")
        controls = inspect_active_ui_controls(window_title=title)
        return DesktopInspectResult(True, app_name, title, controls, "ok")

    def safe_type_into(self, app_name: str, text: str, *, approved: bool = False) -> VerifiedActionResult:
        """Focus target app, confirm foreground window matches, then type safely."""
        if self.verifier.is_cancelled:
            return VerifiedActionResult(False, False, "type_text", "cancelled", "Action cancelled by STOP.")

        fres = focus_application(app_name)
        if not fres.get("ok"):
            return VerifiedActionResult(False, False, "type_text", "error", str(fres.get("reason", "focus_failed")))

        def _exec() -> None:
            active = (self._observe_title() or "").lower()
            if app_name.strip().lower() not in active:
                raise RuntimeError(f"Foreground mismatch: expected '{app_name}', got '{active}'.")
            if self._type_fn is not None:
                self._type_fn(text)
            else:
                from jarvis.os.gui_input import send_unicode_text
                send_unicode_text(text)

        res = self.verifier.execute_verified(
            "type_text",
            _exec,
            self._observe_title,
            expected_title_contains=app_name,
            approved=approved,
        )
        if res.ok and res.status == "verified":
            return VerifiedActionResult(
                ok=True,
                verified=False,
                action="type_text",
                status="unverified",
                message=f"Input dispatched to '{app_name}'; text insertion not independently verified.",
                before_title=res.before_title,
                after_title=res.after_title,
            )
        return res

    def safe_close(self, app_name: str) -> VerifiedActionResult:
        """Gracefully close an existing matching window (never launches a new instance)."""
        return self.verifier.execute_verified(
            "close_window",
            lambda: close_application(app_name),
            self._observe_title,
        )
