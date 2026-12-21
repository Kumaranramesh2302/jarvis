"""Provider failover, resource limits, and graceful degradation (Stage 29)."""

from __future__ import annotations

from typing import Callable, List


class ResilienceEngine:
    """Manages provider failover chains and resource concurrency limits."""

    def __init__(self, max_concurrent_tasks: int = 4) -> None:
        self._max_concurrent = max_concurrent_tasks
        self._active_tasks = 0

    def can_accept_task(self) -> bool:
        return self._active_tasks < self._max_concurrent

    def execute_with_failover(
        self, providers: List[Callable[[], str]]
    ) -> str:
        last_err: Exception | None = None
        for fn in providers:
            try:
                return fn()
            except Exception as exc:
                last_err = exc
                continue
        raise RuntimeError(f"All providers failed: {last_err}")
