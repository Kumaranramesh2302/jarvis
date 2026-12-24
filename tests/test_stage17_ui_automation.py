"""Stage 17 tests: Lightweight Windows UI Automation Accessibility-Tree Reader."""

from __future__ import annotations

import json
import unittest

from jarvis.os.ui_automation import (
    find_controls,
    inspect_active_ui_controls,
    parse_uia_json,
)


class TestStage17UIAutomation(unittest.TestCase):
    def test_parse_uia_json_and_password_redaction(self) -> None:
        raw = json.dumps(
            [
                {"name": "Search", "control_type": "ControlType.Edit", "automation_id": "searchBox", "is_enabled": True, "is_password": False},
                {"name": "supersecret", "control_type": "ControlType.Edit", "automation_id": "pwd", "is_enabled": True, "is_password": True},
                {"name": "Submit", "control_type": "ControlType.Button", "automation_id": "btnOk", "is_enabled": True, "is_password": False},
            ]
        )
        ctrls = parse_uia_json(raw)
        self.assertEqual(len(ctrls), 3)
        self.assertEqual(ctrls[1].name, "[REDACTED_PASSWORD_FIELD]")

        edits = find_controls(ctrls, control_type="edit")
        self.assertEqual([c.name for c in edits], ["Search"])  # password field excluded

        buttons = find_controls(ctrls, control_type="button", name_contains="sub")
        self.assertEqual([c.name for c in buttons], ["Submit"])

    def test_protected_window_returns_empty_controls(self) -> None:
        self.assertEqual(inspect_active_ui_controls("User Account Control"), [])


if __name__ == "__main__":
    unittest.main()
