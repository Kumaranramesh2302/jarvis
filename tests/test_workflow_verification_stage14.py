"""Tests for Stage 14: Workflow Verification."""

import unittest

from jarvis.orchestration.workflow_models import Workflow, WorkflowStep
from jarvis.orchestration.workflow_verifier import WorkflowVerifier


class TestWorkflowVerificationStage14(unittest.TestCase):
    def test_incomplete_workflow_not_verified(self) -> None:
        wf = Workflow(
            "wf-1",
            "Obj",
            [WorkflowStep("s1", "A", "system_info", status="failed", error="boom")],
        )
        rep = WorkflowVerifier().verify(wf)
        self.assertFalse(rep.verified)
        self.assertEqual(rep.failed_steps, ["s1"])
