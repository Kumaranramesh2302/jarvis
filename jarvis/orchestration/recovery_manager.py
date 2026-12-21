"""Failure classification and safe recovery manager."""

from __future__ import annotations

from dataclasses import dataclass

from jarvis.orchestration.workflow_models import WorkflowStep


@dataclass(frozen=True)
class RecoveryDecision:
    action: str  # "retry" | "pause_uncertain" | "fail"
    reason: str


class RecoveryManager:
    """Determines whether a failed step can be safely retried or must pause."""

    def decide(self, step: WorkflowStep, error: str) -> RecoveryDecision:
        if not step.idempotent:
            return RecoveryDecision(
                action="pause_uncertain",
                reason=(
                    f"Non-idempotent step '{step.step_id}' failed ({error}); "
                    "pausing for user verification instead of repeating."
                ),
            )
        if step.retryable and step.attempts <= step.max_retries:
            return RecoveryDecision(
                action="retry",
                reason=f"Retryable step '{step.step_id}' attempt {step.attempts}/{step.max_retries}.",
            )
        return RecoveryDecision(
            action="fail",
            reason=f"Step '{step.step_id}' exceeded retries or is non-retryable: {error}",
        )
