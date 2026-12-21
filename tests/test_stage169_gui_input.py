"""Stage 169: Native Win32 GUI Input & ActionEngine Planning Tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.assistant.action_engine import ActionExecutionEngine
from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.os.gui_input import get_active_window_title
from jarvis.security.permissions import PermissionManager


class TestStage169GuiInput(unittest.TestCase):
    def test_get_active_window_title_returns_str(self) -> None:
        title = get_active_window_title()
        self.assertIsInstance(title, str)

    def test_notepad_type_requires_input_permission(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pa = PersonalAssistantCoordinator(data_dir=Path(td))
            perms = PermissionManager()  # 'input' is False by default
            eng = ActionExecutionEngine(pa, perms, workspace_root=Path(td))

            res_denied = eng.execute("Notepad open panni hello jarvis nu type pannu.")
            self.assertTrue(res_denied.handled)
            self.assertFalse(res_denied.verified)
            self.assertIn("Permission 'input' denied", res_denied.message)

    def test_stage169_commands_plan_and_mocked_typing_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pa = PersonalAssistantCoordinator(data_dir=Path(td))
            perms = PermissionManager()
            perms.grant("application")
            perms.grant("browser")
            perms.grant("input")
            eng = ActionExecutionEngine(pa, perms, workspace_root=Path(td))

            self.assertEqual(eng.plan("Jarvis, Chrome open pannu.")[0].tool, "launch_app")
            self.assertEqual(eng.plan("Calculator open pannu.")[0].tool, "launch_app")
            self.assertEqual(eng.plan("Notepad open panni hello jarvis nu type pannu.")[0].tool, "notepad_type")
            self.assertEqual(eng.plan("Notepad-la test complete nu type pannu.")[0].tool, "type_active")
            self.assertEqual(eng.plan("Chrome-la Python internship search pannu.")[0].tool, "search_google")

            with patch(
                "jarvis.assistant.action_engine.open_notepad_and_type",
                return_value={"launched": True, "pid": 9999, "typed": True, "chars_sent": 12, "target_window": "Untitled - Notepad"},
            ):
                res = eng.execute("Notepad open panni hello jarvis nu type pannu.")
                self.assertTrue(res.verified)
                self.assertIn("12 chars", res.message)


if __name__ == "__main__":
    unittest.main()
