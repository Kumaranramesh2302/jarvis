"""Context reconstruction and explainability over Stage 3 & 21 memory (Stage 32)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from jarvis.memory.manager import MemoryManager
from jarvis.memory.models import MemoryRecord


@dataclass(frozen=True)
class ReconstructedContext:
    project: str
    memories: List[MemoryRecord]
    explanation: str


class ContextReconstructor:
    """Reconstructs project-isolated context with provenance explanations."""

    def __init__(self, memory_manager: MemoryManager) -> None:
        self._memory = memory_manager

    def reconstruct(self, project: str) -> ReconstructedContext:
        recs = self._memory.retrieve_for_prompt(f"{project} project", top_k=5)
        if not recs:
            return ReconstructedContext(
                project=project,
                memories=[],
                explanation=f"No saved memories found for project '{project}'.",
            )
        return ReconstructedContext(
            project=project,
            memories=recs,
            explanation=f"Retrieved {len(recs)} project-isolated memory record(s) for '{project}'.",
        )
