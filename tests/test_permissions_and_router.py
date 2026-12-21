"""Unit tests for PermissionManager and conversational tool router."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.assistant.tool_router import route_natural_command
from jarvis.security.permissions import PermissionManager


class TestPermissionsAndRouter(unittest.TestCase):
    def test_permission_grant_revoke_and_routing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pa = PersonalAssistantCoordinator(data_dir=Path(td))
            perms = PermissionManager()

            # system is granted by default
            res = route_natural_command("Jarvis, RAM evlo irukku?", pa, perms)
            self.assertTrue(res["executed"])
            self.assertEqual(res["tool"], "get_system_stats")

            # browser search requires 'browser' permission
            res_b = route_natural_command("Jarvis, browser search Python", pa, perms)
            self.assertFalse(res_b["executed"])

            # grant browser -> succeeds
            perms.grant("browser")
            res_b2 = route_natural_command("Jarvis, browser search Python", pa, perms)
            self.assertTrue(res_b2["executed"])
            self.assertEqual(res_b2["tool"], "build_search_url")

            # revoke browser -> blocked again
            perms.revoke("browser")
            res_b3 = route_natural_command("Jarvis, browser search Python", pa, perms)
            self.assertFalse(res_b3["executed"])

            # ordinary conversation -> not routed as action
            res_chat = route_natural_command("What is the weather today?", pa, perms)
            self.assertFalse(res_chat["executed"])


if __name__ == "__main__":
    unittest.main()
