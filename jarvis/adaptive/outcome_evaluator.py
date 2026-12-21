"""Deterministic outcome evaluator separating technical success from satisfaction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from jarvis.adaptive.feedback_models import OutcomeStatus
from jarvis.orchestration.workflow_verifier import WorkflowReport


@dataclass(frozen=True)
class EvaluationResult:
    status: OutcomeStatus
    user_satisfied: Optional[bool]
    missing_evidence: bool


class OutcomeEvaluator:
    """Evaluates workflow outcomes using verification evidence."""

    def evaluate(
        self,
        report: WorkflowReport,
        *,
        cancelled: bool = False,
        user_satisfied: Optional[bool] = None,
    ) -> EvaluationResult:
        if cancelled:
            return EvaluationResult(OutcomeStatus.CANCELLED, user_satisfied, False)
        if not report.completed_steps and not report.failed_steps:
            return EvaluationResult(OutcomeStatus.UNVERIFIED, user_satisfied, True)
        if report.verified:
            return EvaluationResult(OutcomeStatus.SUCCESSFUL, user_satisfied, False)
        if report.completed_steps and report.failed_steps:
            return EvaluationResult(OutcomeStatus.PARTIALLY_SUCCESSFUL, user_satisfied, False)
        return EvaluationResult(OutcomeStatus.FAILED, user_satisfied, False)
