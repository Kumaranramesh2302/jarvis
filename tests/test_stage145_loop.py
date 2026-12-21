"""Stage 145: Full Autonomous Loop Simulation & Restart Recovery Tests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.stage145_loop import (
    Stage145FullLoop,
    export_rich_handoff,
    parse_handoff_response,
)


class TestStage145Loop(unittest.TestCase):
    def test_full_12_step_autonomous_loop_and_restart_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ws = root / "proj"
            ws.mkdir()
            db = str(root / "loop.db")
            handoffs = root / "handoffs"

            loop = Stage145FullLoop(ws, db, handoffs)
            task = loop.queue.enqueue("Implement calc module with tests")
            dequeued = loop.queue.dequeue_next()
            self.assertIsNotNone(dequeued)

            # Simulate restart before completion -> recover_in_progress
            loop2 = Stage145FullLoop(ws, db, handoffs)
            self.assertEqual(loop2.resume_from_restart(), 1)
            resumed = loop2.queue.dequeue_next()
            self.assertEqual(resumed.task_id, task.task_id)

            # Run multi-file engineering cycle with intentional bug -> debug fix
            broken = {
                "calc.py": "def mul(a, b):\n    return a + b\n",
                "test_calc.py": (
                    "import unittest\nfrom calc import mul\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_mul(self):\n        self.assertEqual(mul(3, 4), 12)\n"
                    "if __name__ == '__main__':\n"
                    "    unittest.main()\n"
                ),
            }
            report = loop2.engine.run_engineering_cycle(
                resumed.objective,
                planned_edits=broken,
                test_command=[sys.executable, "-B", "test_calc.py"],
                debugger=lambda _e, _m: {"calc.py": "def mul(a, b):\n    return a * b\n"},
            )
            self.assertTrue(report.passed, msg=report.last_error)
            self.assertGreaterEqual(report.debug_attempts, 1)

            # Export rich ChatGPT handoff JSON
            pkg_path = export_rich_handoff(
                handoffs,
                task_description=resumed.objective,
                project_context=loop2.engine.understand_project(),
                report=report,
            )
            self.assertTrue(pkg_path.is_file())
            pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
            self.assertFalse(pkg["web_session_access"])
            self.assertIn("calc.py", pkg["changed_files"])

            # Parse simulated ChatGPT response into next task
            sim_resp = json.dumps(
                {
                    "next_objective": "Add division helper with zero-guard",
                    "approved": True,
                    "source": "simulated_chatgpt",
                }
            )
            parsed = parse_handoff_response(sim_resp)
            next_t = loop2.queue.enqueue(parsed["next_objective"])
            self.assertEqual(next_t.objective, "Add division helper with zero-guard")


if __name__ == "__main__":
    unittest.main()
