"""Automated tests for Stage 26: Decision Intelligence."""

import unittest

from jarvis.decision_intelligence.decision_engine import (
    DecisionOption,
    DecisionSupportEngine,
)


class TestDecisionIntelligenceStage26(unittest.TestCase):
    def test_multi_criteria_analysis_and_uncertainty(self) -> None:
        eng = DecisionSupportEngine()
        unc = eng.analyze([], {"cost": 1.0})
        self.assertTrue(unc.uncertain)
        self.assertIsNone(unc.recommended_option)

        opts = [
            DecisionOption("SQLite", {"cost": 10.0, "simplicity": 9.0}),
            DecisionOption("Postgres", {"cost": 6.0, "simplicity": 5.0}),
        ]
        res = eng.analyze(opts, {"cost": 0.5, "simplicity": 0.5})
        self.assertEqual(res.recommended_option, "SQLite")
        self.assertEqual(res.confidence, "high")
