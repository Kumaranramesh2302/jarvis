"""Tests for Stage 14: Approval Enforcement & Invalidation."""

import unittest

from jarvis.orchestration.approval_manager import ApprovalManager
from jarvis.orchestration.workflow_models import AuthorizationLevel, WorkflowStep


class TestWorkflowApprovalStage14(unittest.TestCase):
    def test_material_change_invalidates_approval(self) -> None:
        am = ApprovalManager()
        step = WorkflowStep("s1", "Write", "create_file", params={"path": "a.txt"}, auth_level=AuthorizationLevel.CONFIRM_REQUIRED)
        am.approve("wf-1", step)
        self.assertTrue(am.is_approved("wf-1", step))

        step.params["path"] = "b.txt"
        self.assertFalse(am.is_approved("wf-1", step))
