"""Unit and live-workspace tests for Stage 143 AutonomousEngineeringEngine."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.stage143_engine import (
    AutonomousEngineeringEngine,
    parse_dev_command,
)


class TestStage143Engine(unittest.TestCase):
    def test_conversational_dev_commands(self) -> None:
        self.assertEqual(parse_dev_command("Jarvis, indha project-ah inspect pannu."), "inspect")
        self.assertEqual(parse_dev_command("Jarvis, indha error fix pannu."), "debug")
        self.assertEqual(parse_dev_command("Jarvis, next development task continue pannu."), "continue")
        self.assertEqual(parse_dev_command("Jarvis, enna work mudichirukka?"), "status")

    def test_outside_workspace_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            eng = AutonomousEngineeringEngine(Path(td))
            with self.assertRaises(PermissionError):
                eng.run_engineering_cycle(
                    "Escape workspace",
                    planned_edits={"../outside.py": "x = 1\n"},
                )

    def test_multifile_debug_fix_and_clean_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            eng = AutonomousEngineeringEngine(ws, max_debug_retries=2)

            # Intentional bug: add(a, b) returns a - b
            broken_edits = {
                "math_ops.py": "def add(a, b):\n    return a - b\n",
                "formatter.py": "from math_ops import add\ndef fmt(a, b):\n    return f'sum={add(a, b)}'\n",
                "test_app.py": (
                    "import unittest\n"
                    "from formatter import fmt\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_fmt(self):\n"
                    "        self.assertEqual(fmt(2, 3), 'sum=5')\n"
                    "if __name__ == '__main__':\n"
                    "    unittest.main()\n"
                ),
            }

            def fix_bug(err: str, _edits: dict) -> dict:
                if "AssertionError" in err:
                    return {"math_ops.py": "def add(a, b):\n    return a + b\n"}
                return {}

            report = eng.run_engineering_cycle(
                "Implement math_ops + formatter + tests",
                planned_edits=broken_edits,
                test_command=[sys.executable, "-B", "test_app.py"],
                debugger=fix_bug,
                rollback_on_complete=True,
            )

            self.assertTrue(report.passed, msg=report.last_error)
            self.assertEqual(report.tests_ran, 1)
            self.assertGreaterEqual(report.debug_attempts, 1)
            self.assertTrue(report.rolled_back)
            self.assertFalse((ws / "math_ops.py").exists())
            self.assertIn("+def add(a, b):", report.diffs["math_ops.py"])


if __name__ == "__main__":
    unittest.main()
