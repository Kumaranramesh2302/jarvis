"""Tests for Stage 15: Feedback Collector."""

import unittest

from jarvis.adaptive.adaptive_errors import FeedbackValidationError
from jarvis.adaptive.feedback_collector import FeedbackCollector


class TestFeedbackCollectorStage15(unittest.TestCase):
    def test_collect_and_pause(self) -> None:
        fc = FeedbackCollector()
        rec = fc.collect("This workflow was useful.")
        self.assertEqual(rec.sentiment, "positive")

        fc.pause()
        with self.assertRaises(FeedbackValidationError):
            fc.collect("Good")
