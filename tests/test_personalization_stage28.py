"""Automated tests for Stage 28: Adaptive Personalization."""

import unittest

from jarvis.personalization.personalization_engine import PersonalizationEngine


class TestPersonalizationStage28(unittest.TestCase):
    def test_routine_detection_and_reset(self) -> None:
        pe = PersonalizationEngine()
        pe.record_routine_observation("morning_briefing")
        pe.record_routine_observation("morning_briefing")
        self.assertEqual(pe.suggest_routines(min_count=3), [])

        pe.record_routine_observation("morning_briefing")
        self.assertEqual(pe.suggest_routines(min_count=3), ["morning_briefing"])

        pe.reset()
        self.assertEqual(pe.suggest_routines(min_count=3), [])
