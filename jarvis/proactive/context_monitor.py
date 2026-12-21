"""Notification policy and intrusion prevention (Stage 34)."""

from __future__ import annotations

from typing import Set


class NotificationPolicy:
    """Prevents repetitive alerts and respects dismissal persistence."""

    def __init__(self, max_per_hour: int = 5) -> None:
        self._max_per_hour = max_per_hour
        self._sent_count = 0
        self._dismissed: Set[str] = set()

    def dismiss(self, rec_id: str) -> None:
        self._dismissed.add(rec_id)

    def can_notify(self, rec_id: str) -> bool:
        if rec_id in self._dismissed or self._sent_count >= self._max_per_hour:
            return False
        self._sent_count += 1
        return True
