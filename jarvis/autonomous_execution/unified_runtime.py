"""Stage 44: Unified Autonomous Agent Runtime."""

from __future__ import annotations

from typing import List

from jarvis.autonomous_execution.autonomous_runner import AutonomousRunner
from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_verifier import WorkflowReport
from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class UnifiedAgentRuntime:
    """Connects OrchestrationEngine, AutonomousRunner, and PermissionGovernance."""

    def __init__(
        self,
        orchestration: OrchestrationEngine,
        governance: PermissionGovernance | None = None,
    ) -> None:
        self.orchestration = orchestration
        self.runner = AutonomousRunner(orchestration)
        self.governance = governance or PermissionGovernance()

    def execute_goal(
        self,
        objective: str,
        steps: List[WorkflowStep],
        idempotency_key: str,
        *,
        risk: RiskLevel = RiskLevel.LOW,
        confirmed: bool = False,
    ) -> WorkflowReport:
        if not self.governance.authorize(risk, confirmed=confirmed):
            raise PermissionError("Execution blocked by PermissionGovernance.")
        wf = self.orchestration.create_and_save(objective, steps)
        return self.runner.resume_workflow(wf.workflow_id, idempotency_key)
