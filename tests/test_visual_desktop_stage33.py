"""Tests for Stage 33: Reliable Visual Desktop Intelligence."""

import unittest

from jarvis.desktop.visual_state import VisualActionVerifier, VisualStateSnapshot


class TestVisualDesktopStage33(unittest.TestCase):
    def test_unexpected_dialog_detected(self) -> None:
        v = VisualActionVerifier()
        ok, msg = v.verify_transition(
            "notepad",
            VisualStateSnapshot("notepad", "Untitled", ["Save changes?"]),
        )
        self.assertFalse(ok)
        self.assertIn("Unexpected dialog", msg)

        ok2, _ = v.verify_transition(
            "notepad",
            VisualStateSnapshot("notepad", "Untitled", []),
        )
        self.assertTrue(ok2)
