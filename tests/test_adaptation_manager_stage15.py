"""Tests for Stage 15: Adaptation Manager."""

import unittest

from jarvis.adaptive.adaptation_manager import AdaptationManager
from jarvis.adaptive.adaptive_errors import AdaptationPermissionError
from jarvis.adaptive.feedback_models import AdaptationProposal
from jarvis.adaptive.preference_learner import PreferenceLearner


class TestAdaptationManagerStage15(unittest.TestCase):
    def test_approval_and_rollback(self) -> None:
        pl = PreferenceLearner()
        pl.set_explicit("depth", "detailed")
        am = AdaptationManager(pl)
        prop = AdaptationProposal(
            "p1", "depth", "detailed", "concise", "User feedback", ["fb-1"], "Faster", "Less detail"
        )
        am.submit(prop)

        with self.assertRaises(AdaptationPermissionError):
            am.approve_and_apply("p1", confirmed=False)

        am.approve_and_apply("p1", confirmed=True)
        self.assertEqual(pl.get("depth"), "concise")

        am.rollback("p1")
        self.assertEqual(pl.get("depth"), "detailed")
