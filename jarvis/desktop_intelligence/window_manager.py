"""Window discovery and focus management (Stage 16)."""

from __future__ import annotations

from typing import List, Optional

from jarvis.desktop_intelligence.application_registry import ApplicationRegistry
from jarvis.desktop_intelligence.desktop_errors import ApplicationNotAllowedError
from jarvis.desktop_intelligence.desktop_models import WindowInfo


class WindowManager:
    """Discovers and focuses approved desktop windows."""

    def __init__(
        self,
        registry: Optional[ApplicationRegistry] = None,
        mock_windows: Optional[List[WindowInfo]] = None,
    ) -> None:
        self._registry = registry or ApplicationRegistry()
        self._windows: List[WindowInfo] = mock_windows or []

    def list_windows(self) -> List[WindowInfo]:
        return list(self._windows)

    def get_active_window(self) -> Optional[WindowInfo]:
        for w in self._windows:
            if w.is_active:
                return w
        return None

    def focus_window(self, app_id: str) -> WindowInfo:
        if not self._registry.is_allowed(app_id):
            raise ApplicationNotAllowedError(f"Application '{app_id}' is not allowlisted.")
        for idx, w in enumerate(self._windows):
            if w.app_id.lower() == app_id.lower():
                updated = WindowInfo(w.window_id, w.title, w.app_id, is_active=True)
                self._windows[idx] = updated
                return updated
        raise ApplicationNotAllowedError(f"No open window found for '{app_id}'.")
