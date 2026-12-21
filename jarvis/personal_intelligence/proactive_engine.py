"""Evidence-based Proactive Assistance Engine with opt-out and duplicate suppression."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Set

from jarvis.personal_intelligence.goal_manager import GoalManager, GoalStatus
from jarvis.personal_intelligence.task_manager import TaskManager


@dataclass(frozen=True)
class ProactiveSuggestion:
    kind: str
    message: str
    requires_approval: bool = False


class ProactiveEngine:
    """Generates evidence-based suggestions without inventing activity."""

    def __init__(
        self,
        task_manager: TaskManager,
        goal_manager: GoalManager,
        enabled: bool = True,
    ) -> None:
        self._tasks = task_manager
        self._goals = goal_manager
        self._enabled = enabled
        self._seen_keys: Set[str] = set()

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def pause(self) -> None:
        self._enabled = False

    def resume(self) -> None:
        self._enabled = True

    def generate_suggestions(
        self, now: Optional[datetime] = None
    ) -> List[ProactiveSuggestion]:
        if not self._enabled:
            return []

        ref = now or datetime.now().astimezone()
        suggestions: List[ProactiveSuggestion] = []

        for task in self._tasks.get_overdue_tasks(now=ref):
            key = f"overdue:{task.id}"
            if key not in self._seen_keys:
                self._seen_keys.add(key)
                suggestions.append(
                    ProactiveSuggestion(
                        kind="overdue_task",
                        message=f"Task '{task.title}' is overdue.",
                    )
                )

        for goal in self._goals.list_goals(status=GoalStatus.ACTIVE):
            key = f"goal:{goal.id}"
            if goal.milestones and goal.progress_percent < 100.0 and key not in self._seen_keys:
                self._seen_keys.add(key)
                suggestions.append(
                    ProactiveSuggestion(
                        kind="goal_progress",
                        message=f"Goal '{goal.title}' is at {goal.progress_percent}%.",
                    )
                )

        return suggestions
