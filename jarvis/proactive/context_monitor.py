"""Notification policy, quiet hours, DND, and action safety levels (Stage 10)."""

from __future__ import annotations

from typing import Set


def classify_action_level(action: str) -> str:
    """Classify proactive/autonomous actions into Level 1/2/3 safety tiers."""
    key = (action or "").strip().lower()
    if any(w in key for w in ("send_email", "delete", "purchase", "pay", "transfer", "shell", "uninstall", "format")):
        return "LEVEL_3_APPROVAL_REQUIRED"
    if any(w in key for w in ("draft", "reminder", "task", "organize")):
        return "LEVEL_2_REVERSIBLE"
    return "LEVEL_1_INFO"


class NotificationPolicy:
    """Prevents repetitive alerts and respects dismissal, quiet hours, and DND."""

    def __init__(
        self,
        max_per_hour: int = 5,
        enabled: bool = True,
        dnd: bool = False,
        quiet_start_hour: int = 22,
        quiet_end_hour: int = 7,
    ) -> None:
        self._max_per_hour = max_per_hour
        self._enabled = bool(enabled)
        self._dnd = bool(dnd)
        self._quiet_start_hour = int(quiet_start_hour)
        self._quiet_end_hour = int(quiet_end_hour)
        self._sent_count = 0
        self._dismissed: Set[str] = set()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)

    def set_dnd(self, dnd: bool) -> None:
        self._dnd = bool(dnd)

    def is_quiet_hour(self, hour: int) -> bool:
        if self._quiet_start_hour > self._quiet_end_hour:
            return hour >= self._quiet_start_hour or hour < self._quiet_end_hour
        return self._quiet_start_hour <= hour < self._quiet_end_hour

    def dismiss(self, rec_id: str) -> None:
        self._dismissed.add(rec_id)

    def can_notify(self, rec_id: str, hour: int | None = None, conversation_active: bool = False) -> bool:
        if not self._enabled or self._dnd or conversation_active:
            return False
        if hour is not None and self.is_quiet_hour(hour):
            return False
        if rec_id in self._dismissed or self._sent_count >= self._max_per_hour:
            return False
        self._sent_count += 1
        return True
