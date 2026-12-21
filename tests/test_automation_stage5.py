"""Automated tests for Stage 5: Windows Automation & Tool Execution."""

import json
import tempfile
import unittest
from pathlib import Path

from jarvis.automation.executor import ActionExecutor, AuditLogger, redact_secrets
from jarvis.automation.registry import ActionRegistry
from jarvis.intelligence.planner import TaskPlanner, TaskStatus


class TestAutomationStage5(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name) / "ws"
        self.workspace.mkdir()
        self.audit_log = Path(self._tmp.name) / "audit.jsonl"
        self.registry = ActionRegistry(workspace_root=self.workspace)
        self.audit = AuditLogger(log_path=self.audit_log)
        self.executor = ActionExecutor(self.registry, self.audit)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_read_only_actions_succeed(self) -> None:
        res_sys = self.executor.execute("system_info")
        self.assertTrue(res_sys.success)
        self.assertIn("OS:", res_sys.output)

        res_ws = self.executor.execute("list_workspace")
        self.assertTrue(res_ws.success)

    def test_unwhitelisted_action_and_app_blocked(self) -> None:
        res = self.executor.execute("run_arbitrary_shell", {"cmd": "del *.*"})
        self.assertFalse(res.success)
        self.assertIn("Blocked unwhitelisted action", res.error or "")

        res_app = self.executor.execute(
            "open_app", {"app": "powershell"}, confirmed=True
        )
        self.assertFalse(res_app.success)
        self.assertIn("not in the approved whitelist", res_app.error or "")

    def test_workspace_file_ops_and_directory_traversal_blocked(self) -> None:
        # Create & read inside workspace with confirmation
        res_create = self.executor.execute(
            "create_file",
            {"path": "notes.txt", "content": "Hello JARVIS"},
            confirmed=True,
        )
        self.assertTrue(res_create.success)

        res_read = self.executor.execute("read_file", {"path": "notes.txt"})
        self.assertTrue(res_read.success)
        self.assertEqual(res_read.output, "Hello JARVIS")

        # Directory traversal must be blocked
        res_escape = self.executor.execute("read_file", {"path": "../secret.txt"})
        self.assertFalse(res_escape.success)
        self.assertIn("Access denied", res_escape.error or "")

    def test_state_changing_approval_denial_and_dry_run(self) -> None:
        res_denied = self.executor.execute(
            "create_file",
            {"path": "blocked.txt", "content": "x"},
            approval_callback=lambda _a, _p: False,
        )
        self.assertFalse(res_denied.success)
        self.assertTrue(res_denied.requires_confirmation)

        res_dry = self.executor.execute(
            "open_app", {"app": "notepad"}, dry_run=True
        )
        self.assertTrue(res_dry.success)
        self.assertTrue(res_dry.dry_run)

    def test_duplicate_execution_protection(self) -> None:
        r1 = self.executor.execute(
            "create_file",
            {"path": "once.txt", "content": "1"},
            confirmed=True,
            idempotency_key="job-1",
        )
        self.assertTrue(r1.success)

        r2 = self.executor.execute(
            "create_file",
            {"path": "once.txt", "content": "2"},
            confirmed=True,
            idempotency_key="job-1",
        )
        self.assertFalse(r2.success)
        self.assertIn("Duplicate execution blocked", r2.error or "")

    def test_audit_logging_and_secret_redaction(self) -> None:
        self.assertEqual(
            redact_secrets("token=sk-1234567890abcdef1234"),
            "[REDACTED]",
        )
        self.executor.execute("system_info")
        lines = self.audit_log.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1)
        entry = json.loads(lines[0])
        self.assertEqual(entry["operation"], "system_info")
        self.assertEqual(entry["execution_status"], "success")

    def test_planner_integration_with_executor(self) -> None:
        planner = TaskPlanner()
        plan = planner.create_plan("Check system info, then list workspace")
        executed = self.executor.run_plan(
            planner,
            plan,
            {1: ("system_info", {}), 2: ("list_workspace", {})},
        )
        self.assertTrue(executed.is_complete())
        self.assertEqual(executed.steps[0].status, TaskStatus.COMPLETED)
        self.assertEqual(executed.steps[1].status, TaskStatus.COMPLETED)
