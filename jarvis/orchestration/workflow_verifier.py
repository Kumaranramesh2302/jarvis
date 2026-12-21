"""Workflow outcome verification and completion reporting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from jarvis.orchestration.workflow_models import Workflow


@dataclass(frozen=True)
class WorkflowReport:
    workflow_id: str
    objective: str
    completed_steps: List[str]
    failed_steps: List[str]
    progress_percent: float
    verified: bool


class WorkflowVerifier:
    """Independently verifies workflow completion and outputs."""

    def verify(self, wf: Workflow) -> WorkflowReport:
        completed = [s.step_id for s in wf.steps if s.status == "completed" and s.output]
        failed = [s.step_id for s in wf.steps if s.status in ("failed", "waiting")]
        verified = len(completed) == len(wf.steps) and len(failed) == 0
        return WorkflowReport(
            workflow_id=wf.workflow_id,
            objective=wf.objective,
            completed_steps=completed,
            failed_steps=failed,
            progress_percent=wf.progress_percent,
            verified=verified,
        )
