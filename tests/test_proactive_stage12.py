"""Tests for Stage 12: Proactive Assistance Engine."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.personal_intelligence.goal_manager import GoalManager
from jarvis.personal_intelligence.proactive_engine import ProactiveEngine
from jarvis.personal_intelligence.task_manager import TaskManager


class TestProactiveStage12(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        db = Path(self._tmp.name) / "personal.db"
        self.tm = TaskManager(db_path=db)
        self.gm = GoalManager(db_path=db)
        self.pe = ProactiveEngine(self.tm, self.gm)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_suggestions_dedup_and_opt_out(self) -> None:
        now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        self.tm.create_task("Submit report", due_at=now - timedelta(hours=2))

        s1 = self.pe.generate_suggestions(now=now)
        self.assertEqual(len(s1), 1)
        self.assertEqual(s1[0].kind, "overdue_task")

        # Duplicate suppressed
        s2 = self.pe.generate_suggestions(now=now)
        self.assertEqual(len(s2), 0)

        # Opt-out respected
        self.pe.pause()
        self.assertFalse(self.pe.is_enabled)
        self.assertEqual(self.pe.generate_suggestions(now=now), [])
