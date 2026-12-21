"""Tests for Stage 14: Workflow Planner & Cycle Detection."""

import unittest

from jarvis.orchestration.orchestration_errors import WorkflowValidationError
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_planner import WorkflowPlanner


class TestWorkflowPlannerStage14(unittest.TestCase):
    def test_circular_dependency_rejected(self) -> None:
        planner = WorkflowPlanner()
        s1 = WorkflowStep("s1", "A", "system_info", depends_on=["s2"])
        s2 = WorkflowStep("s2", "B", "system_info", depends_on=["s1"])
        with self.assertRaises(WorkflowValidationError):
            planner.create_workflow("Cycle", [s1, s2])

    def test_unknown_dependency_rejected(self) -> None:
        planner = WorkflowPlanner()
        s1 = WorkflowStep("s1", "A", "system_info", depends_on=["missing"])
        with self.assertRaises(WorkflowValidationError):
            planner.create_workflow("Missing", [s1])
