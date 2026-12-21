"""Tests for Stage 15: Recommendation Engine."""

import unittest

from jarvis.adaptive.feedback_models import OutcomeStatus
from jarvis.adaptive.pattern_analyzer import RecurringPattern
from jarvis.adaptive.recommendation_engine import RecommendationEngine


class TestRecommendationEngineStage15(unittest.TestCase):
    def test_dedup_dismiss_and_pause(self) -> None:
        re = RecommendationEngine()
        pat = [RecurringPattern("doc_parse", OutcomeStatus.FAILED, 2, ["wf-1", "wf-2"])]
        recs = re.generate(pat)
        self.assertEqual(len(recs), 1)

        re.dismiss(recs[0].id)
        self.assertEqual(re.generate(pat), [])
