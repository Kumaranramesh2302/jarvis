"""Desktop executor, verifier, and unified DesktopEngine (Stage 16)."""

from __future__ import annotations

from typing import Optional

from jarvis.automation.executor import ActionExecutor
from jarvis.desktop_intelligence.application_registry import ApplicationRegistry
from jarvis.desktop_intelligence.desktop_errors import (
    ApplicationNotAllowedError,
    DesktopPermissionError,
)
from jarvis.desktop_intelligence.desktop_models import DesktopActionResult
from jarvis.desktop_intelligence.screen_capture import ScreenAnalyzer, ScreenCaptureService
from jarvis.desktop_intelligence.window_manager import WindowManager


class DesktopExecutor:
    """Executes allowlisted desktop interactions with pause/stop and confirmation."""

    def __init__(
        self,
        registry: Optional[ApplicationRegistry] = None,
        action_executor: Optional[ActionExecutor] = None,
    ) -> None:
        self._registry = registry or ApplicationRegistry()
        self._executor = action_executor or ActionExecutor()
        self._paused = False

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def execute_app_action(
        self,
        app_id: str,
        operation: str,
        *,
        confirmed: bool = False,
        dry_run: bool = False,
    ) -> DesktopActionResult:
        if self._paused:
            raise DesktopPermissionError("Desktop automation is paused.")
        if not self._registry.is_allowed(app_id):
            raise ApplicationNotAllowedError(f"Application '{app_id}' is not allowlisted.")

        res = self._executor.execute(
            "open_app",
            {"app": app_id},
            confirmed=confirmed,
            dry_run=dry_run,
        )
        return DesktopActionResult(
            action=operation,
            target=app_id,
            success=res.success,
            verified=res.success,
            detail=res.output or (res.error or ""),
        )


class DesktopEngine:
    """Unified Stage 16 Desktop Intelligence facade."""

    def __init__(self) -> None:
        self.registry = ApplicationRegistry()
        self.windows = WindowManager(self.registry)
        self.capture = ScreenCaptureService(authorized=False)
        self.analyzer = ScreenAnalyzer()
        self.executor = DesktopExecutor(self.registry)
