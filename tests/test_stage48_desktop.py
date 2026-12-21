"""Tests for Stage 48: Desktop Workflow Runner."""

import unittest

from jarvis.desktop.visual_state import VisualStateSnapshot
from jarvis.desktop_intelligence.workflow_runner import DesktopWorkflowRunner


class TestStage48Desktop(unittest.TestCase):
    def test_verify_step(self) -> None:
        ok, _ = DesktopWorkflowRunner().verify_step("notepad", VisualStateSnapshot("notepad", "Untitled", []))
        self.assertTrue(ok)
