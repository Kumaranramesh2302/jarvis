"""Tests for Stage 34: Proactive Assistance & Intrusion Prevention."""

import unittest

from jarvis.proactive.context_monitor import NotificationPolicy


class TestProactiveStage34(unittest.TestCase):
    def test_dismissal_and_rate_limit(self) -> None:
        pol = NotificationPolicy(max_per_hour=2)
        self.assertTrue(pol.can_notify("r1"))
        pol.dismiss("r2")
        self.assertFalse(pol.can_notify("r2"))
        self.assertTrue(pol.can_notify("r3"))
        self.assertFalse(pol.can_notify("r4"))
