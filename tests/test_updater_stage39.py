"""Tests for Stage 39: Update Management."""

import unittest

from jarvis.updater.update_manager import UpdateManager


class TestUpdaterStage39(unittest.TestCase):
    def test_update_approval_and_rollback(self) -> None:
        um = UpdateManager("0.1.0")
        with self.assertRaises(PermissionError):
            um.apply_update("0.2.0", approved=False)
        self.assertEqual(um.apply_update("0.2.0", approved=True), "0.2.0")
        self.assertEqual(um.rollback(), "0.1.0")
