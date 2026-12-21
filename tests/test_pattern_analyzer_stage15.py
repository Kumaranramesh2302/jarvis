"""Tests for Stage 15: Pattern Analyzer."""

import unittest

from jarvis.adaptive.feedback_models import ExperienceRecord, OutcomeStatus
from jarvis.adaptive.pattern_analyzer import PatternAnalyzer


class TestPatternAnalyzerStage15(unittest.TestCase):
    def test_minimum_evidence_threshold(self) -> None:
        pa = PatternAnalyzer(min_evidence=2)
        r1 = ExperienceRecord(1, "wf-1", "doc_parse", OutcomeStatus.FAILED)
        self.assertEqual(pa.find_patterns([r1]), [])

        r2 = ExperienceRecord(2, "wf-2", "doc_parse", OutcomeStatus.FAILED)
        patterns = pa.find_patterns([r1, r2])
        self.assertEqual(len(patterns), 1)
        self.assertEqual(patterns[0].occurrences, 2)
