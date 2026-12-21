"""Automated tests for Stage 8: Secure Plugin Ecosystem."""

import tempfile
import time
import unittest
from pathlib import Path

from jarvis.automation.executor import AuditLogger
from jarvis.plugins.manifest import validate_manifest
from jarvis.plugins.plugin_errors import ManifestValidationError, PluginError
from jarvis.plugins.plugin_manager import PluginManager
from jarvis.plugins.registry import PluginTool


class TestPluginsStage8(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.audit = AuditLogger(log_path=Path(self._tmp.name) / "audit.jsonl")
        self.pm = PluginManager(audit_logger=self.audit)
        self.pm.load_builtins()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_manifest_validation_and_rejection(self) -> None:
        with self.assertRaises(ManifestValidationError):
            validate_manifest({"plugin_id": "BAD ID!", "name": "x"})

        with self.assertRaises(ManifestValidationError):
            validate_manifest(
                {
                    "plugin_id": "ok-id",
                    "name": "Ok",
                    "version": "not-semver",
                    "description": "d",
                    "author": "a",
                    "entry_point": "m:f",
                }
            )

    def test_duplicate_plugin_rejected(self) -> None:
        m = self.pm.registry.get("builtin-calculator").manifest
        with self.assertRaises(PluginError):
            self.pm.registry.register(m, [])

    def test_builtin_calculator_and_sysinfo(self) -> None:
        res_calc = self.pm.execute("calculate", {"expression": "2 + 3 * 4"})
        self.assertTrue(res_calc.success)
        self.assertEqual(res_calc.output, "14.0")

        res_sys = self.pm.execute("plugin_system_info")
        self.assertTrue(res_sys.success)
        self.assertIn("OS:", res_sys.output)

    def test_permission_denial_grant_and_revoke(self) -> None:
        # Denied by default
        res_denied = self.pm.execute("add_note", {"text": "Buy milk"})
        self.assertFalse(res_denied.success)
        self.assertIn("lacks required permission", res_denied.error or "")

        # Grant -> succeeds
        self.pm.permissions.grant("builtin-notes", "memory.write")
        res_ok = self.pm.execute("add_note", {"text": "Buy milk"})
        self.assertTrue(res_ok.success)

        # Revoke -> denied again
        self.pm.permissions.revoke("builtin-notes", "memory.write")
        res_revoked = self.pm.execute("add_note", {"text": "Buy eggs"})
        self.assertFalse(res_revoked.success)

    def test_enable_disable_and_timeout_recovery(self) -> None:
        self.pm.registry.set_enabled("builtin-calculator", False)
        res_disabled = self.pm.execute("calculate", {"expression": "1+1"})
        self.assertFalse(res_disabled.success)

        # Timeout test
        slow_manifest = validate_manifest(
            {
                "plugin_id": "slow-plugin",
                "name": "Slow",
                "version": "1.0.0",
                "description": "d",
                "author": "a",
                "entry_point": "m:f",
            }
        )
        self.pm.executor._timeout = 0.1
        self.pm.registry.register(
            slow_manifest,
            [PluginTool("hang", "hangs", lambda _a: time.sleep(0.5) or "ok")],
        )
        res_to = self.pm.execute("hang")
        self.assertFalse(res_to.success)
        self.assertIn("timed out", res_to.error or "")
