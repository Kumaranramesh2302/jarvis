"""Intelligent memory retrieval with project isolation and relevance ranking."""

from __future__ import annotations

import re
from typing import List, Optional

from jarvis.memory.long_term import LongTermMemory
from jarvis.memory.models import MemoryCategory, MemoryRecord

_TOKEN_RE = re.compile(r"[A-Za-z0-9\u0B80-\u0BFF]+")


class MemoryRetriever:
    """Retrieves relevant, project-isolated memories for a user query."""

    def __init__(self, long_term: LongTermMemory) -> None:
        self._long_term = long_term

    def retrieve(
        self,
        query: str,
        project: Optional[str] = None,
        category: Optional[MemoryCategory] = None,
        top_k: int = 3,
    ) -> List[MemoryRecord]:
        """Return up to top_k relevant memories. Never invents memories."""
        candidates = self._long_term.list_all(
            category=category, project=project, limit=100
        )
        if not candidates:
            return []

        # Strict project isolation: when no project is specified, exclude project-specific memories
        if project is None:
            candidates = [c for c in candidates if c.project is None]

        query_tokens = {t.lower() for t in _TOKEN_RE.findall(query or "") if len(t) > 2}
        if not query_tokens:
            return candidates[:top_k] if project is not None else []

        scored: List[tuple[float, MemoryRecord]] = []
        for rec in candidates:
            rec_tokens = {t.lower() for t in _TOKEN_RE.findall(rec.content)}
            overlap = len(query_tokens & rec_tokens)
            if overlap == 0 and project is None:
                continue
            score = overlap * 2.0 + rec.importance
            scored.append((score, rec))

        scored.sort(key=lambda item: (item[0], item[1].updated_at), reverse=True)
        return [rec for _, rec in scored[:top_k]]
