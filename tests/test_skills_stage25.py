"""Automated tests for Stage 25: Extensible Skills Ecosystem."""

import unittest

from jarvis.skills.skill_engine import SkillEngine, SkillManifest


class TestSkillsStage25(unittest.TestCase):
    def test_install_approval_permissions_and_uninstall(self) -> None:
        eng = SkillEngine()
        m = SkillManifest("study-assist", "Study Assistant", "1.0.0", "Study", ("memory.read",))

        with self.assertRaises(PermissionError):
            eng.install(m, lambda a: f"Quiz: {a.get('topic')}", approved=False)

        eng.install(m, lambda a: f"Quiz: {a.get('topic')}", approved=True)

        with self.assertRaises(PermissionError):
            eng.execute("study-assist", {"topic": "Physics"})

        eng.grant_permission("study-assist", "memory.read")
        self.assertEqual(eng.execute("study-assist", {"topic": "Physics"}), "Quiz: Physics")
        self.assertTrue(eng.uninstall("study-assist"))
