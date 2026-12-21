"""Tests for Stage 50: Proactive Routine Manager."""

import unittest

from jarvis.proactive.routine_manager import RoutineManager


class TestStage50Proactive(unittest.TestCase):
    def test_routine_add_and_disable(self) -> None:
        rm = RoutineManager()
        r = rm.add("daily_review", "09:00")
        self.assertTrue(r.enabled)
        rm.disable("daily_review")
        self.assertFalse(rm._routines["daily_review"].enabled)
