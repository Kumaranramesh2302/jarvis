"""Tests for Stage 45: Observability & Metrics."""

import unittest

from jarvis.observability.metrics import MetricsCollector


class TestStage45Observability(unittest.TestCase):
    def test_metrics_collection(self) -> None:
        mc = MetricsCollector()
        mc.record_request("/api/v1/health", 10.0)
        mc.record_request("/api/v1/chat", 20.0, error=True)
        self.assertEqual(mc.request_count, 2)
        self.assertEqual(mc.error_count, 1)
        self.assertEqual(mc.avg_latency_ms, 15.0)
