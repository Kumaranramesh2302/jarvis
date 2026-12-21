"""Approval-gated update manager with rollback (Stage 39)."""

from __future__ import annotations


class UpdateManager:
    """Manages version updates with explicit user approval and rollback."""

    def __init__(self, current_version: str = "0.1.0") -> None:
        self.current_version = current_version
        self.previous_version: str | None = None

    def apply_update(self, new_version: str, *, approved: bool = False) -> str:
        if not approved:
            raise PermissionError("Explicit user approval required to apply update.")
        self.previous_version = self.current_version
        self.current_version = new_version
        return self.current_version

    def rollback(self) -> str:
        if self.previous_version is None:
            raise RuntimeError("No previous version available for rollback.")
        self.current_version = self.previous_version
        self.previous_version = None
        return self.current_version
