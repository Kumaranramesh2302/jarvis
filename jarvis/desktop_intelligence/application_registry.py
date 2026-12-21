"""Allowlisted application capability registry (Stage 16)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class AppCapability:
    app_id: str
    display_name: str
    supported_ops: tuple[str, ...]
    platform: str = "win32"
    available: bool = True


class ApplicationRegistry:
    """Maintains approved desktop applications and their capabilities."""

    def __init__(self) -> None:
        self._apps: Dict[str, AppCapability] = {
            "notepad": AppCapability("notepad", "Notepad", ("open", "focus", "type_text")),
            "calc": AppCapability("calc", "Calculator", ("open", "focus")),
            "explorer": AppCapability("explorer", "File Explorer", ("open", "focus")),
        }

    def is_allowed(self, app_id: str) -> bool:
        return app_id.strip().lower() in self._apps

    def get(self, app_id: str) -> Optional[AppCapability]:
        return self._apps.get(app_id.strip().lower())

    def list_apps(self) -> List[AppCapability]:
        return list(self._apps.values())
