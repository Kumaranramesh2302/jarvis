"""Project-isolated intelligence combining TaskManager and MemoryManager."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from jarvis.memory.manager import MemoryManager
from jarvis.memory.models import MemoryRecord
from jarvis.personal_intelligence.task_manager import (
    PersonalTask,
    PersonalTaskStatus,
    TaskManager,
)


@dataclass(frozen=True)
class ProjectSummary:
    project: str
    pending_tasks: List[PersonalTask]
    completed_tasks: List[PersonalTask]
    memories: List[MemoryRecord]


class ProjectTracker:
    """Provides strictly project-isolated summaries."""

    def __init__(self, task_manager: TaskManager, memory_manager: MemoryManager) -> None:
        self._tasks = task_manager
        self._memory = memory_manager

    def get_project_summary(self, project: str) -> ProjectSummary:
        pending = self._tasks.list_tasks(
            project=project, status=PersonalTaskStatus.PENDING
        )
        completed = self._tasks.list_tasks(
            project=project, status=PersonalTaskStatus.COMPLETED
        )
        memories = self._memory.retrieve_for_prompt(f"{project} project", top_k=5)
        return ProjectSummary(
            project=project,
            pending_tasks=pending,
            completed_tasks=completed,
            memories=memories,
        )
