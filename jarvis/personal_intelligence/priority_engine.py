"""Explainable task prioritization engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional

from jarvis.personal_intelligence.task_manager import (
    PersonalTask,
    PersonalTaskStatus,
    TaskManager,
)


@dataclass(frozen=True)
class PrioritizedTask:
    task: PersonalTask
    score: float
    reason: str


class PriorityEngine:
    """Ranks pending tasks transparently without mutating user-defined priorities."""

    def rank_tasks(
        self,
        task_manager: TaskManager,
        now: Optional[datetime] = None,
    ) -> List[PrioritizedTask]:
        ref = now or datetime.now().astimezone()
        pending = task_manager.list_tasks(status=PersonalTaskStatus.PENDING)
        ranked: List[PrioritizedTask] = []

        for t in pending:
            reasons: List[str] = [f"user_priority={t.priority}"]
            score = float(6 - t.priority) * 10.0

            if t.due_at is not None:
                if t.due_at < ref:
                    score += 50.0
                    reasons.append("overdue")
                elif t.due_at <= ref + timedelta(hours=24):
                    score += 25.0
                    reasons.append("due_within_24h")

            if not task_manager.can_start(t.id):
                score -= 30.0
                reasons.append("blocked_by_dependency")

            ranked.append(
                PrioritizedTask(task=t, score=score, reason=", ".join(reasons))
            )

        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked
