"""Tests for Stage 15: Experience Store."""

import tempfile
import unittest
from pathlib import Path

from jarvis.adaptive.experience_store import ExperienceStore
from jarvis.adaptive.feedback_models import FeedbackRecord


class TestExperienceStoreStage15(unittest.TestCase):
    def test_save_list_and_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ExperienceStore(Path(tmp) / "ad.db")
            fid = store.save_feedback(FeedbackRecord(None, "api_key=sk-1234567890abcdef", "negative", "english"))
            items = store.list_feedback()
            self.assertEqual(len(items), 1)
            self.assertIn("[REDACTED]", items[0].text)
            self.assertTrue(store.delete_feedback(fid))
            self.assertEqual(store.list_feedback(), [])
