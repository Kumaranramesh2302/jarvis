"""Tests for Stage 15: Learning Engine Integration."""

import tempfile
import unittest
from pathlib import Path

from jarvis.adaptive.feedback_models import ExperienceRecord, OutcomeStatus
from jarvis.adaptive.learning_engine import LearningEngine


class TestLearningIntegrationStage15(unittest.TestCase):
    def test_offline_learning_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            le = LearningEngine(db_path=Path(tmp) / "ad.db")
            le.store.save_experience(ExperienceRecord(None, "wf-1", "ocr", OutcomeStatus.FAILED))
            le.store.save_experience(ExperienceRecord(None, "wf-2", "ocr", OutcomeStatus.FAILED))
            patterns = le.analyzer.find_patterns(le.store.list_experiences())
            recs = le.recommendations.generate(patterns)
            self.assertEqual(len(recs), 1)
            self.assertIn("ocr", recs[0].message)
