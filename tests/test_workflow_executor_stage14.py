"""Tests for Stage 14: Workflow Executor."""

import tempfile
import unittest
from pathlib import Path

from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestWorkflowExecutorStage14(unittest.TestCase):
    def test_sequential_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            wf = eng.create_and_save(
                "Check system",
                [WorkflowStep("s1", "SysInfo", "system_info")],
            )
            rep = eng.execute(wf.workflow_id)
            self.assertTrue(rep.verified)
            self.assertEqual(rep.progress_percent, 100.0)
