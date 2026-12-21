"""Tests for Stage 15: Multilingual Feedback."""

import unittest

from jarvis.adaptive.feedback_collector import FeedbackCollector


class TestLearningMultilingualStage15(unittest.TestCase):
    def test_tanglish_feedback(self) -> None:
        fc = FeedbackCollector()
        rec = fc.collect("Indha answer romba lengthy-ah irukku.", language="tanglish")
        self.assertEqual(rec.sentiment, "negative")
        self.assertEqual(rec.language, "tanglish")
