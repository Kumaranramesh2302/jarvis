"""Tests for Stage 12: Personal Task Manager & Priority Engine."""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.personal_intelligence.priority_engine import PriorityEngine
from jarvis.personal_intelligence.task_manager import PersonalTaskStatus, TaskManager


class TestPersonalTasksStage12(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tm = TaskManager(db_path=Path(self._tmp.name) / "personal.db")
        self.pe = PriorityEngine()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_dependencies_and_priority_ranking(self) -> None:
        now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        t1 = self.tm.create_task("Write schema", priority=2, due_at=now - timedelta(hours=1))
        t2 = self.tm.create_task("Run migration", priority=1, depends_on=[t1.id])

        self.assertTrue(self.tm.can_start(t1.id))
        self.assertFalse(self.tm.can_start(t2.id))

        ranked = self.pe.rank_tasks(self.tm, now=now)
        self.assertEqual(ranked[0].task.id, t1.id)
        self.assertIn("overdue", ranked[0].reason)

        self.tm.set_status(t1.id, PersonalTaskStatus.COMPLETED)
        self.assertTrue(self.tm.can_start(t2.id))
