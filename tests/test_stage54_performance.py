"""Tests for Stage 54: Performance & Percentile Profiler."""

import unittest

from jarvis.observability.load_profiler import compute_percentiles


class TestStage54Performance(unittest.TestCase):
    def test_percentiles(self) -> None:
        res = compute_percentiles([10.0, 20.0, 30.0, 40.0, 50.0])
        self.assertEqual(res["p50"], 30.0)
        self.assertGreaterEqual(res["p99"], res["p95"])
