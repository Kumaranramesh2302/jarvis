"""Tests for Stage 15: Learning Privacy & Project Isolation."""

import tempfile
import unittest
from pathlib import Path

from jarvis.adaptive.experience_store import ExperienceStore
from jarvis.adaptive.feedback_models import FeedbackRecord


class TestLearningPrivacyStage15(unittest.TestCase):
    def test_project_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ExperienceStore(Path(tmp) / "ad.db")
            store.save_feedback(FeedbackRecord(None, "Good", "positive", "english", project="Alpha"))
            store.save_feedback(FeedbackRecord(None, "Slow", "negative", "english", project="Beta"))

            alpha = store.list_feedback(project="Alpha")
            self.assertEqual(len(alpha), 1)
            self.assertEqual(alpha[0].text, "Good")
