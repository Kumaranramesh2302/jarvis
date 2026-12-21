"""Tests for Stage 14: Orchestration Integration."""

import tempfile
import unittest
from pathlib import Path

from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import AuthorizationLevel, WorkflowStatus, WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestOrchestrationIntegrationStage14(unittest.TestCase):
    def test_approval_gate_and_cancel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            wf = eng.create_and_save(
                "Consequential",
                [WorkflowStep("s1", "Sys", "system_info", auth_level=AuthorizationLevel.CONFIRM_REQUIRED)],
            )
            rep1 = eng.execute(wf.workflow_id)
            self.assertFalse(rep1.verified)
            self.assertEqual(eng.state.load(wf.workflow_id).status, WorkflowStatus.AWAITING_APPROVAL)

            eng.approve_step(wf.workflow_id, "s1")
            rep2 = eng.execute(wf.workflow_id)
            self.assertTrue(rep2.verified)
