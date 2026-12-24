"""Stage 17 tests: Unified DesktopOperator integration."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from jarvis.os.desktop_operator import DesktopOperator


class TestStage17DesktopOperator(unittest.TestCase):
    def test_safe_type_into_verifies_foreground_and_stops_on_mismatch(self) -> None:
        typed = []
        op = DesktopOperator(
            title_observer=lambda: "notes.txt - Notepad",
            type_fn=typed.append,
        )
        with patch("jarvis.os.desktop_operator.focus_application", return_value={"ok": True, "title": "notes.txt - Notepad"}):
            res = op.safe_type_into("Notepad", "hello jarvis")
            self.assertTrue(res.ok)
            self.assertFalse(res.verified)
            self.assertEqual(res.status, "unverified")
            self.assertEqual(typed, ["hello jarvis"])

        # Mismatch prevents typing into wrong window
        typed2 = []
        op2 = DesktopOperator(
            title_observer=lambda: "GitHub - Google Chrome",
            type_fn=typed2.append,
        )
        with patch("jarvis.os.desktop_operator.focus_application", return_value={"ok": True, "title": "notes.txt - Notepad"}):
            res2 = op2.safe_type_into("Notepad", "should not type")
            self.assertFalse(res2.ok)
            self.assertEqual(res2.status, "error")
            self.assertEqual(typed2, [])

    def test_stop_cancellation_prevents_typing(self) -> None:
        typed = []
        op = DesktopOperator(title_observer=lambda: "notes.txt - Notepad", type_fn=typed.append)
        op.cancel()
        res = op.safe_type_into("Notepad", "blocked")
        self.assertEqual(res.status, "cancelled")
        self.assertEqual(typed, [])

    def test_safe_close_calls_close_application(self) -> None:
        op = DesktopOperator(title_observer=lambda: "Desktop")
        with patch("jarvis.os.desktop_operator.close_application", return_value={"ok": True, "title": "Notepad"}) as mock_close:
            res = op.safe_close("Notepad")
            self.assertTrue(res.ok)
            mock_close.assert_called_once_with("Notepad")


if __name__ == "__main__":
    unittest.main()
