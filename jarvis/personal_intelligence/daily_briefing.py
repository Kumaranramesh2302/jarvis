"""Offline-first Daily Briefing generator using real stored data."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from jarvis.automation.scheduler import PersistentScheduler, ReminderStatus
from jarvis.personal_intelligence.goal_manager import GoalManager, GoalStatus
from jarvis.personal_intelligence.task_manager import PersonalTaskStatus, TaskManager


class DailyBriefingGenerator:
    """Generates accurate daily briefings from persisted scheduler, tasks, and goals."""

    def __init__(
        self,
        scheduler: PersistentScheduler,
        task_manager: TaskManager,
        goal_manager: GoalManager,
    ) -> None:
        self._scheduler = scheduler
        self._tasks = task_manager
        self._goals = goal_manager

    def generate(self, now: Optional[datetime] = None) -> str:
        ref = now or datetime.now().astimezone()
        pending_rems = len(self._scheduler.list_reminders(status=ReminderStatus.PENDING))
        pending_tasks = len(self._tasks.list_tasks(status=PersonalTaskStatus.PENDING))
        overdue_tasks = len(self._tasks.get_overdue_tasks(now=ref))
        active_goals = len(self._goals.list_goals(status=GoalStatus.ACTIVE))

        return (
            f"Daily Briefing: {pending_tasks} pending task(s) "
            f"({overdue_tasks} overdue), {pending_rems} pending reminder(s), "
            f"and {active_goals} active goal(s)."
        )
