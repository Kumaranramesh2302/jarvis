"""Tests for Stage 14: Workflow Persistence Across Restarts."""

import tempfile
import unittest
from pathlib import Path

from jarvis.orchestration.workflow_models import Workflow, WorkflowStatus, WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore


class TestWorkflowPersistenceStage14(unittest.TestCase):
    def test_save_and_load_across_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "wf.db"
            s1 = WorkflowStateStore(db)
            wf = Workflow("wf-123", "Persist", [WorkflowStep("s1", "Step", "system_info")], WorkflowStatus.READY)
            s1.save(wf)

            s2 = WorkflowStateStore(db)
            loaded = s2.load("wf-123")
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.objective, "Persist")
