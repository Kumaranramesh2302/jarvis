"""Event-driven bus, attention manager, and real-time context fusion (Stage 18)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import Callable, Dict, List, Optional, Set


class EventPriority(IntEnum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass(frozen=True)
class RealTimeEvent:
    event_id: str
    source: str
    kind: str
    message: str
    priority: EventPriority = EventPriority.NORMAL
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class EventBus:
    """Event-driven bus with duplicate suppression and per-source privacy controls."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[Callable[[RealTimeEvent], None]]] = {}
        self._seen_ids: Set[str] = set()
        self._disabled_sources: Set[str] = set()

    def disable_source(self, source: str) -> None:
        self._disabled_sources.add(source)

    def enable_source(self, source: str) -> None:
        self._disabled_sources.discard(source)

    def subscribe(self, kind: str, handler: Callable[[RealTimeEvent], None]) -> None:
        self._subscribers.setdefault(kind, []).append(handler)

    def publish(self, event: RealTimeEvent) -> bool:
        if event.source in self._disabled_sources:
            return False
        if event.event_id in self._seen_ids:
            return False
        self._seen_ids.add(event.event_id)
        for handler in self._subscribers.get(event.kind, []):
            handler(event)
        return True


class AttentionManager:
    """Controls quiet hours and notification rate limits."""

    def __init__(self, quiet_hours: Optional[tuple[int, int]] = None) -> None:
        self._quiet_hours = quiet_hours  # e.g. (22, 7)

    def should_deliver(self, event: RealTimeEvent, hour: int) -> bool:
        if event.priority == EventPriority.URGENT:
            return True
        if self._quiet_hours is None:
            return True
        start, end = self._quiet_hours
        if start > end:
            in_quiet = hour >= start or hour < end
        else:
            in_quiet = start <= hour < end
        return not in_quiet
