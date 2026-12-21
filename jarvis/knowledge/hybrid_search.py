"""Stage 53: Hybrid local search with source trust classification."""

from __future__ import annotations

from typing import List

from jarvis.knowledge.knowledge_engine import KnowledgeEngine
from jarvis.knowledge.knowledge_models import ResearchReport


class HybridKnowledgeSearch:
    def __init__(self, engine: KnowledgeEngine) -> None:
        self._engine = engine

    def search(self, query: str) -> ResearchReport:
        return self._engine.research(query, use_online=False)
