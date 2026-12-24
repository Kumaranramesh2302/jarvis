"""Stage 17 Remediation tests: Universal Window Control & Close/Focus Intent Routing."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from jarvis.assistant.action_engine import ActionExecutionEngine
from jarvis.os.universal_window import WindowInfo, close_application, find_windows


class TestStage17UniversalControl(unittest.TestCase):
    def test_close_notepad_never_plans_launch_app(self) -> None:
        eng = ActionExecutionEngine(coordinator=None, permissions=None)  # type: ignore[arg-type]
        steps = eng.plan("Close Notepad")
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0].tool, "close_window")
        self.assertEqual(steps[0].params["name"], "notepad")

    def test_focus_and_switch_plan_focus_window(self) -> None:
        eng = ActionExecutionEngine(coordinator=None, permissions=None)  # type: ignore[arg-type]
        s1 = eng.plan("Switch to VS Code")
        self.assertEqual(s1[0].tool, "focus_window")
        self.assertEqual(s1[0].params["name"], "vs code")

        s2 = eng.plan("Focus Chrome")
        self.assertEqual(s2[0].tool, "focus_window")
        self.assertEqual(s2[0].params["name"], "chrome")

    def test_find_windows_matches_arbitrary_apps(self) -> None:
        wins = [
            WindowInfo(hwnd=1, pid=100, title="notes.txt - Notepad", is_visible=True, is_foreground=False),
            WindowInfo(hwnd=2, pid=200, title="CustomApp v2 - Dashboard", is_visible=True, is_foreground=True),
        ]
        found = find_windows("customapp", windows=wins)
        self.assertEqual([w.hwnd for w in found], [2])

    def test_close_application_refuses_uac_and_handles_missing(self) -> None:
        uac = [WindowInfo(hwnd=9, pid=999, title="User Account Control", is_visible=True, is_foreground=True)]
        with patch("jarvis.os.universal_window.get_running_applications", return_value=uac):
            res = close_application("user account control")
            self.assertFalse(res["ok"])
            self.assertIn("protected", str(res["reason"]).lower())

        with patch("jarvis.os.universal_window.get_running_applications", return_value=[]):
            res2 = close_application("notepad")
            self.assertFalse(res2["ok"])
            self.assertIn("no running window", str(res2["reason"]).lower())


if __name__ == "__main__":
    unittest.main()
