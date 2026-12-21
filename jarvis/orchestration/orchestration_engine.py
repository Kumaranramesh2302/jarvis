"""Unified OrchestrationEngine coordinating planning, approval, execution, and recovery."""

from __future__ import annotations

from typing import List, Optional

from jarvis.orchestration.agent_coordinator import AgentCoordinator
from jarvis.orchestration.approval_manager import ApprovalManager
from jarvis.orchestration.recovery_manager import RecoveryManager
from jarvis.orchestration.workflow_models import (
    AuthorizationLevel,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)
from jarvis.orchestration.workflow_planner import WorkflowPlanner
from jarvis.orchestration.workflow_state import WorkflowStateStore
from jarvis.orchestration.workflow_verifier import WorkflowReport, WorkflowVerifier


class OrchestrationEngine:
    """Coordinates multi-step workflows with persistence, approval, and verification."""

    def __init__(
        self,
        state_store: Optional[WorkflowStateStore] = None,
        coordinator: Optional[AgentCoordinator] = None,
        approvals: Optional[ApprovalManager] = None,
    ) -> None:
        self.planner = WorkflowPlanner()
        self.state = state_store or WorkflowStateStore()
        self.coordinator = coordinator or AgentCoordinator()
        self.approvals = approvals or ApprovalManager()
        self.recovery = RecoveryManager()
        self.verifier = WorkflowVerifier()

    def create_and_save(self, objective: str, steps: List[WorkflowStep]) -> Workflow:
        wf = self.planner.create_workflow(objective, steps)
        self.state.save(wf)
        return wf

    def approve_step(self, workflow_id: str, step_id: str) -> None:
        wf = self.state.load(workflow_id)
        if wf is None:
            return
        for s in wf.steps:
            if s.step_id == step_id:
                self.approvals.approve(workflow_id, s)
                break

    def cancel(self, workflow_id: str) -> Optional[Workflow]:
        wf = self.state.load(workflow_id)
        if wf is None:
            return None
        wf.status = WorkflowStatus.CANCELLED
        self.state.save(wf)
        return wf

    def execute(self, workflow_id: str) -> WorkflowReport:
        wf = self.state.load(workflow_id)
        if wf is None:
            raise ValueError(f"Workflow '{workflow_id}' not found.")
        if wf.status == WorkflowStatus.CANCELLED:
            return self.verifier.verify(wf)

        wf.status = WorkflowStatus.RUNNING
        self.state.save(wf)

        completed_ids = {s.step_id for s in wf.steps if s.status == "completed"}

        for step in wf.steps:
            if step.status == "completed":
                continue
            if any(dep not in completed_ids for dep in step.depends_on):
                step.status = "failed"
                step.error = "Blocked by incomplete dependency."
                wf.status = WorkflowStatus.FAILED
                self.state.save(wf)
                return self.verifier.verify(wf)

            if step.auth_level == AuthorizationLevel.CONFIRM_REQUIRED:
                if not self.approvals.is_approved(wf.workflow_id, step):
                    step.status = "waiting"
                    wf.status = WorkflowStatus.AWAITING_APPROVAL
                    self.state.save(wf)
                    return self.verifier.verify(wf)

            while True:
                step.attempts += 1
                try:
                    out = self.coordinator.execute_tool(step.tool_name, step.params)
                    step.output = out
                    step.status = "completed"
                    completed_ids.add(step.step_id)
                    self.state.save(wf)
                    break
                except Exception as exc:
                    decision = self.recovery.decide(step, str(exc))
                    if decision.action == "retry":
                        continue
                    if decision.action == "pause_uncertain":
                        step.status = "waiting"
                        step.error = decision.reason
                        wf.status = WorkflowStatus.PAUSED
                        self.state.save(wf)
                        return self.verifier.verify(wf)
                    step.status = "failed"
                    step.error = decision.reason
                    wf.status = WorkflowStatus.FAILED
                    self.state.save(wf)
                    return self.verifier.verify(wf)

        wf.status = WorkflowStatus.COMPLETED
        self.state.save(wf)
        return self.verifier.verify(wf)
