"""Unit tests for Stage 144 AntigravityIDEAdapter and ChatGPTHandoffAdapter."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous.stage144_bridge import (
    AntigravityIDEAdapter,
    ChatGPTHandoffAdapter,
)


class TestStage144Bridge(unittest.TestCase):
    def test_antigravity_adapter_reports_honest_blocked_without_cli(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            adapter = AntigravityIDEAdapter(Path(td))
            if adapter.cli_executable is None:
                hc = adapter.health_check()
                self.assertEqual(hc.status, "BLOCKED")
                sub = adapter.submit_task("Add feature")
                self.assertFalse(sub["submitted"])
                self.assertEqual(sub["status"], "BLOCKED")

    def test_chatgpt_handoff_exports_package(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            handoff = ChatGPTHandoffAdapter(Path(td) / "handoffs")
            p = handoff.export_handoff_package("Stage 144", {"passed": True})
            self.assertTrue(p.is_file())
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertFalse(data["web_session_access"])
            self.assertEqual(data["objective"], "Stage 144")


if __name__ == "__main__":
    unittest.main()
