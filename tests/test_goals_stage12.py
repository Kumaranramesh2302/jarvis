"""Tests for Stage 12: Goal Management."""

import tempfile
import unittest
from pathlib import Path

from jarvis.personal_intelligence.goal_manager import GoalManager, GoalStatus


class TestGoalsStage12(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "personal.db"
        self.gm = GoalManager(db_path=self.db)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_goal_lifecycle_and_progress(self) -> None:
        g = self.gm.create_goal("Learn DSA", priority=1)
        self.assertEqual(g.progress_percent, 0.0)

        self.gm.add_milestone(g.id, "Arrays")
        self.gm.add_milestone(g.id, "Trees")
        self.gm.complete_milestone(g.id, "Arrays")

        updated = self.gm.get_goal(g.id)
        self.assertEqual(updated.progress_percent, 50.0)

        self.gm.set_status(g.id, GoalStatus.PAUSED)
        self.assertEqual(self.gm.get_goal(g.id).status, GoalStatus.PAUSED)

        with self.assertRaises(PermissionError):
            self.gm.delete_goal(g.id, confirmed=False)
        self.assertTrue(self.gm.delete_goal(g.id, confirmed=True))
