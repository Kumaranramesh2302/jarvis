"""Tests for Stage 12: Daily Briefing Generator."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.automation.notifications import MockNotifier
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.personal_intelligence.daily_briefing import DailyBriefingGenerator
from jarvis.personal_intelligence.goal_manager import GoalManager
from jarvis.personal_intelligence.task_manager import TaskManager


class TestDailyBriefingStage12(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.sched = PersistentScheduler(db_path=tmp_path / "rem.db", notifier=MockNotifier())
        self.tm = TaskManager(db_path=tmp_path / "personal.db")
        self.gm = GoalManager(db_path=tmp_path / "personal.db")
        self.briefing = DailyBriefingGenerator(self.sched, self.tm, self.gm)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_briefing_uses_real_stored_counts(self) -> None:
        now = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
        self.sched.create_reminder("Standup", now + timedelta(hours=1))
        self.tm.create_task("Fix bug", due_at=now - timedelta(hours=1))
        self.gm.create_goal("Finish Stage 12")

        text = self.briefing.generate(now=now)
        self.assertIn("1 pending task(s)", text)
        self.assertIn("1 overdue", text)
        self.assertIn("1 pending reminder(s)", text)
        self.assertIn("1 active goal(s)", text)
