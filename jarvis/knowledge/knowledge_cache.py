"""Local research cache separate from persistent personal memory."""

from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple

from jarvis.knowledge.knowledge_models import SearchResult


class ResearchCache:
    """In-memory TTL cache for research queries."""

    def __init__(self, ttl_seconds: float = 300.0) -> None:
        self._ttl = ttl_seconds
        self._store: Dict[str, Tuple[float, List[SearchResult]]] = {}

    def get(self, query: str) -> Optional[List[SearchResult]]:
        key = query.strip().lower()
        entry = self._store.get(key)
        if entry is None:
            return None
        ts, results = entry
        if (time.monotonic() - ts) > self._ttl:
            self._store.pop(key, None)
            return None
        return results

    def set(self, query: str, results: List[SearchResult]) -> None:
        self._store[query.strip().lower()] = (time.monotonic(), results)

    def clear(self) -> None:
        self._store.clear()
