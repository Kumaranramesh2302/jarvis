"""Tests for Stage 14: Workflow Models."""

import unittest

from jarvis.orchestration.workflow_models import Workflow, WorkflowStatus, WorkflowStep


class TestWorkflowModelsStage14(unittest.TestCase):
    def test_progress_calculation(self) -> None:
        wf = Workflow(
            workflow_id="wf-1",
            objective="Test",
            steps=[
                WorkflowStep("s1", "One", "system_info", status="completed"),
                WorkflowStep("s2", "Two", "system_info", status="pending"),
            ],
            status=WorkflowStatus.RUNNING,
        )
        self.assertEqual(wf.progress_percent, 50.0)
