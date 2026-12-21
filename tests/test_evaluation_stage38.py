"""Tests for Stage 38: Evaluation & Regression Tracking."""

import unittest

from jarvis.evaluation.regression_tracker import BenchmarkRecord, RegressionTracker


class TestEvaluationStage38(unittest.TestCase):
    def test_regression_detection(self) -> None:
        rt = RegressionTracker()
        rt.record(BenchmarkRecord("0.1.0", "language", 30, 30))
        self.assertFalse(rt.has_regression(BenchmarkRecord("0.1.1", "language", 30, 30)))
        self.assertTrue(rt.has_regression(BenchmarkRecord("0.1.2", "language", 28, 30)))
