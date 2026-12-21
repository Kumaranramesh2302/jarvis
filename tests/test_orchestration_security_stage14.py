"""Tests for Stage 14: Orchestration Security."""

import tempfile
import unittest
from pathlib import Path

from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStatus, WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestOrchestrationSecurityStage14(unittest.TestCase):
    def test_cancelled_workflow_cannot_execute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            wf = eng.create_and_save("Run", [WorkflowStep("s1", "Sys", "system_info")])
            eng.cancel(wf.workflow_id)
            rep = eng.execute(wf.workflow_id)
            self.assertFalse(rep.verified)
            self.assertEqual(eng.state.load(wf.workflow_id).status, WorkflowStatus.CANCELLED)
