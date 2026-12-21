"""Unit tests for Stage 142 DevEnvironmentInfo and WorkspaceDevExecutor."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.stage142_env import WorkspaceDevExecutor, inspect_dev_environment


class TestStage142Env(unittest.TestCase):
    def test_inspect_dev_environment_returns_python(self) -> None:
        info = inspect_dev_environment()
        self.assertTrue(bool(info.python_path))

    def test_workspace_edit_diff_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            ex = WorkspaceDevExecutor(ws)
            res = ex.apply_text_change("hello.py", "print('hello')\n")
            self.assertEqual(res["execution_source"], "workspace_executor")
            self.assertIn("+print('hello')", res["diff"])
            self.assertTrue((ws / "hello.py").is_file())

            self.assertTrue(ex.rollback_file("hello.py"))
            self.assertFalse((ws / "hello.py").exists())

    def test_destructive_operation_requires_approval(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ex = WorkspaceDevExecutor(Path(td), approval_gate=lambda _op: False)
            out = ex.run_destructive_operation("deploy production")
            self.assertFalse(out["approved"])
            self.assertFalse(out["executed"])


if __name__ == "__main__":
    unittest.main()
