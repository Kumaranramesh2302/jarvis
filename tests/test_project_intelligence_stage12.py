"""Tests for Stage 12: Project Intelligence & Isolation."""

import tempfile
import unittest
from pathlib import Path

from jarvis.memory.manager import MemoryManager
from jarvis.personal_intelligence.project_tracker import ProjectTracker
from jarvis.personal_intelligence.task_manager import TaskManager


class TestProjectIntelligenceStage12(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        self.tm = TaskManager(db_path=tmp_path / "personal.db")
        self.mm = MemoryManager(db_path=tmp_path / "mem.db")
        self.tracker = ProjectTracker(self.tm, self.mm)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_project_isolation(self) -> None:
        self.tm.create_task("Build API", project="Alpha")
        self.tm.create_task("Design UI", project="Beta")
        self.mm.handle_command("Remember this: Alpha project uses FastAPI.")
        self.mm.handle_command("Remember this: Beta project uses React.")

        alpha = self.tracker.get_project_summary("Alpha")
        self.assertEqual(len(alpha.pending_tasks), 1)
        self.assertEqual(alpha.pending_tasks[0].title, "Build API")
        self.assertTrue(all("FastAPI" in m.content for m in alpha.memories))
