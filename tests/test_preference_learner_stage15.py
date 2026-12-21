"""Tests for Stage 15: Preference Learner."""

import unittest

from jarvis.adaptive.preference_learner import PreferenceLearner


class TestPreferenceLearnerStage15(unittest.TestCase):
    def test_explicit_takes_priority_over_inferred(self) -> None:
        pl = PreferenceLearner()
        pl.set_explicit("language", "tanglish")
        self.assertFalse(pl.propose("language", "english"))
        self.assertEqual(pl.get("language"), "tanglish")

        self.assertTrue(pl.propose("depth", "concise"))
        self.assertIsNone(pl.get("depth"))
        self.assertTrue(pl.approve_proposal("depth"))
        self.assertEqual(pl.get("depth"), "concise")
