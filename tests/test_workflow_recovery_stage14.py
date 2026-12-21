"""Tests for Stage 14: Recovery Manager & Retry Limits."""

import unittest

from jarvis.orchestration.recovery_manager import RecoveryManager
from jarvis.orchestration.workflow_models import WorkflowStep


class TestWorkflowRecoveryStage14(unittest.TestCase):
    def test_non_idempotent_pauses_instead_of_retrying(self) -> None:
        rm = RecoveryManager()
        step = WorkflowStep("s1", "Send", "send_msg", idempotent=False, retryable=True, max_retries=3, attempts=1)
        dec = rm.decide(step, "network timeout")
        self.assertEqual(dec.action, "pause_uncertain")
