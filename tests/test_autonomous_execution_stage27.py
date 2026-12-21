"""Automated tests for Stage 27: Autonomous Execution & Recovery."""

import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous_execution.autonomous_runner import AutonomousRunner
from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestAutonomousExecutionStage27(unittest.TestCase):
    def test_resume_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            wf = eng.create_and_save("Auto", [WorkflowStep("s1", "Sys", "system_info")])
            runner = AutonomousRunner(eng)

            r1 = runner.resume_workflow(wf.workflow_id, "key-1")
            self.assertTrue(r1.verified)

            r2 = runner.resume_workflow(wf.workflow_id, "key-1")
            self.assertTrue(r2.verified)
