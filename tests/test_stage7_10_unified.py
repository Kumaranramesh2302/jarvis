"""Unified tests for Stages 7, 8, 9, and 10."""

from __future__ import annotations

import unittest

from jarvis.core.language import LanguageAnalyzer
from jarvis.memory.storage import is_sensitive_memory
from jarvis.proactive.context_monitor import NotificationPolicy, classify_action_level


class TestStages7To10(unittest.TestCase):
    # Stage 7: Multilingual Intelligence
    def test_stage7_language_detection_and_explicit_switching(self) -> None:
        la = LanguageAnalyzer()
        self.assertEqual(la.analyze("Hey Jarvis, explain black holes.").response_language, "english")
        self.assertEqual(la.analyze("Jarvis, black hole epdi form aaguthu?").response_language, "tanglish")
        self.assertEqual(la.analyze("Explain quantum computing Tamil la sollu.").response_language, "tamil")
        self.assertEqual(la.analyze("Enakku English la explain pannu.").response_language, "english")
        self.assertEqual(la.analyze("Tanglish la pesu.").response_language, "tanglish")

    # Stage 9: Memory Sensitive-Data Protection
    def test_stage9_sensitive_memory_guard(self) -> None:
        self.assertTrue(is_sensitive_memory("password=supersecret"))
        self.assertTrue(is_sensitive_memory("api_key: 1234567890"))
        self.assertTrue(is_sensitive_memory("AIzaSyFakeKeyValue1234567890abcdef"))
        self.assertTrue(is_sensitive_memory("sk-1234567890abcdefghijklmnop"))
        self.assertFalse(is_sensitive_memory("I prefer Tanglish explanations."))
        self.assertFalse(is_sensitive_memory("Current project is JARVIS 3D desktop."))

    # Stage 10: Proactive Intelligence & Safety Levels
    def test_stage10_notification_policy_quiet_hours_dnd_and_levels(self) -> None:
        pol = NotificationPolicy(max_per_hour=2, enabled=True, dnd=False, quiet_start_hour=22, quiet_end_hour=7)
        self.assertFalse(pol.can_notify("r1", hour=23))  # quiet hours
        self.assertFalse(pol.can_notify("r1", hour=14, conversation_active=True))  # active convo
        self.assertTrue(pol.can_notify("r1", hour=14))
        pol.dismiss("r2")
        self.assertFalse(pol.can_notify("r2", hour=14))
        pol.set_dnd(True)
        self.assertFalse(pol.can_notify("r3", hour=14))
        pol.set_dnd(False)
        pol.set_enabled(False)
        self.assertFalse(pol.can_notify("r3", hour=14))

        self.assertEqual(classify_action_level("send_email"), "LEVEL_3_APPROVAL_REQUIRED")
        self.assertEqual(classify_action_level("delete_file"), "LEVEL_3_APPROVAL_REQUIRED")
        self.assertEqual(classify_action_level("create_reminder"), "LEVEL_2_REVERSIBLE")
        self.assertEqual(classify_action_level("status_summary"), "LEVEL_1_INFO")


if __name__ == "__main__":
    unittest.main()
