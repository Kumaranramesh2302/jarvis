"""Tests for Stage 42: ModelRouter, Health & Offline Routing."""

import unittest

from jarvis.intelligence.model_router import ModelRouter
from jarvis.intelligence.provider import MockProvider


class TestStage42AIRuntime(unittest.TestCase):
    def test_router_circuit_breaker_and_offline_guard(self) -> None:
        router = ModelRouter(failure_threshold=2)
        router.register(MockProvider())
        prov = router.select(preferred="cloud", offline=True)
        self.assertEqual(prov.name, "mock")
        self.assertEqual(router.usage.requests_by_provider["mock"], 1)

        router.mark_failure("mock")
        router.mark_failure("mock")
        with self.assertRaises(RuntimeError):
            router.select(preferred="mock", offline=True)
