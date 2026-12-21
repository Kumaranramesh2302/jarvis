"""Unit tests for Stage 140 AutonomousDevLoop."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.dev_loop import AutonomousDevLoop, DevPhase
from jarvis.autonomous.manager import AutonomousExecutionManager


class TestAutonomousDevLoop(unittest.TestCase):
    def test_full_cycle_persists_checkpoints(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db_path = str(Path(td) / "auto.db")
            mgr = AutonomousExecutionManager(db_path=db_path)
            loop = AutonomousDevLoop(mgr, session_budget_minutes=25)

            res = loop.run_cycle(
                "Add Stage 140 dev loop",
                planner=lambda obj: [f"task_for:{obj}"],
                implementer=lambda tasks: {"files": ["dev_loop.py"], "tasks": tasks},
                tester=lambda: True,
                auditor=lambda impl, ok: ["PASS" if ok else "FAIL"],
                reporter=lambda r: "Proceed to Stage 141",
            )

            self.assertTrue(res.test_passed)
            self.assertEqual(res.status, "completed")
            self.assertEqual(res.next_instruction, "Proceed to Stage 141")
            self.assertEqual(
                res.completed_phases,
                [
                    DevPhase.PLAN.value,
                    DevPhase.IMPLEMENT.value,
                    DevPhase.TEST.value,
                    DevPhase.AUDIT.value,
                    DevPhase.REPORT.value,
                    DevPhase.NEXT_TASK.value,
                ],
            )


if __name__ == "__main__":
    unittest.main()
