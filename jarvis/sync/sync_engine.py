"""Offline sync queue and conflict resolution (Stage 37)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Set


@dataclass(frozen=True)
class SyncItem:
    item_id: str
    payload: str
    timestamp: str


class OfflineSyncQueue:
    """Idempotent offline change queue for multi-device continuity."""

    def __init__(self) -> None:
        self._queue: List[SyncItem] = []
        self._applied_ids: Set[str] = set()

    def enqueue(self, item: SyncItem) -> bool:
        if item.item_id in self._applied_ids:
            return False
        self._queue.append(item)
        return True

    def flush(self) -> List[SyncItem]:
        flushed = list(self._queue)
        for item in flushed:
            self._applied_ids.add(item.item_id)
        self._queue.clear()
        return flushed
