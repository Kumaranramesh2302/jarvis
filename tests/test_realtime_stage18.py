"""Automated tests for Stage 18: Real-Time Awareness."""

import unittest

from jarvis.real_time.engine import (
    AttentionManager,
    EventBus,
    EventPriority,
    RealTimeEvent,
)


class TestRealTimeStage18(unittest.TestCase):
    def test_event_bus_dedup_and_source_privacy(self) -> None:
        bus = EventBus()
        received = []
        bus.subscribe("reminder_due", received.append)

        ev = RealTimeEvent("ev-1", "scheduler", "reminder_due", "Standup")
        self.assertTrue(bus.publish(ev))
        self.assertFalse(bus.publish(ev))  # Duplicate suppressed
        self.assertEqual(len(received), 1)

        bus.disable_source("scheduler")
        self.assertFalse(bus.publish(RealTimeEvent("ev-2", "scheduler", "reminder_due", "X")))

    def test_attention_manager_quiet_hours(self) -> None:
        am = AttentionManager(quiet_hours=(22, 7))
        normal = RealTimeEvent("e1", "sys", "info", "Hi", EventPriority.NORMAL)
        urgent = RealTimeEvent("e2", "sys", "alert", "Urgent", EventPriority.URGENT)

        self.assertFalse(am.should_deliver(normal, hour=23))
        self.assertTrue(am.should_deliver(normal, hour=10))
        self.assertTrue(am.should_deliver(urgent, hour=23))
