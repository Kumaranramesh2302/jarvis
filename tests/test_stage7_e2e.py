"""Stage 7: End-to-End Integration & Diagnostics tests."""

import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.automation.executor import ActionExecutor, AuditLogger
from jarvis.automation.notifications import MockNotifier
from jarvis.automation.registry import ActionRegistry
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.core.diagnostics import run_diagnostics
from jarvis.interface.unified_desktop import UnifiedDesktopController

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestStage7E2E(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_doctor_cli_and_diagnostics(self) -> None:
        checks = run_diagnostics()
        self.assertTrue(any(c.name == "python_runtime" and c.status == "ok" for c in checks))

        proc = subprocess.run(
            [sys.executable, str(ROOT_DIR / "main.py"), "--doctor"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("JARVIS Doctor Report", proc.stdout)

    async def test_full_end_to_end_workflow(self) -> None:
        cfg = JarvisConfig(
            provider_type="mock",
            memory_db_path=str(self.tmp_path / "mem.db"),
        )
        brain = JarvisBrain(config=cfg)
        notifier = MockNotifier()
        sched = PersistentScheduler(
            db_path=self.tmp_path / "rem.db", notifier=notifier
        )
        executor = ActionExecutor(
            ActionRegistry(workspace_root=self.tmp_path),
            AuditLogger(log_path=self.tmp_path / "audit.jsonl"),
        )
        ctrl = UnifiedDesktopController(brain=brain, scheduler=sched)

        # 1. Memory + NLU + Brain
        r_mem = await brain.respond("Remember this: JARVIS Stage 7 is ready.")
        self.assertIn("Saved to memory", r_mem.text)

        # 2. Automation
        res_sys = executor.execute("system_info")
        self.assertTrue(res_sys.success)

        # 3. Scheduler + Unified Desktop
        now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        sched.create_reminder("Review Stage 7", now + timedelta(minutes=5))
        self.assertIn("Review Stage 7", ctrl.handle_tray_action("View Reminders"))
        delivered = sched.check_due_reminders(now=now + timedelta(minutes=5))
        self.assertEqual(len(delivered), 1)
        await ctrl.shutdown()
