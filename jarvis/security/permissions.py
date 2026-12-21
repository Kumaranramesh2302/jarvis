"""Stage: Transparent Least-Privilege Permission Manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Set


PERMISSION_CATEGORIES = (
    "application",
    "file",
    "browser",
    "screen",
    "input",
    "voice",
    "system",
)


@dataclass
class PermissionManager:
    """Tracks user-granted, denied, and revocable permissions by category."""

    granted: Set[str] = field(default_factory=lambda: {"system"})

    def grant(self, category: str) -> None:
        if category not in PERMISSION_CATEGORIES:
            raise ValueError(f"Unknown permission category: {category}")
        self.granted.add(category)

    def revoke(self, category: str) -> None:
        self.granted.discard(category)

    def is_allowed(self, category: str) -> bool:
        return category in self.granted

    def review(self) -> Dict[str, bool]:
        return {cat: (cat in self.granted) for cat in PERMISSION_CATEGORIES}
