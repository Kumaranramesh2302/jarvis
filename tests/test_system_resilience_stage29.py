"""Automated tests for Stage 29: System Resilience."""

import unittest

from jarvis.system_resilience.resilience_engine import ResilienceEngine


class TestSystemResilienceStage29(unittest.TestCase):
    def test_provider_failover_and_limits(self) -> None:
        re = ResilienceEngine(max_concurrent_tasks=2)
        self.assertTrue(re.can_accept_task())

        def _fail() -> str:
            raise ConnectionError("offline")

        def _ok() -> str:
            return "fallback_ok"

        self.assertEqual(re.execute_with_failover([_fail, _ok]), "fallback_ok")
