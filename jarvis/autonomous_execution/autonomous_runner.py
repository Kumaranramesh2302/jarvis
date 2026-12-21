"""Checkpoint-based resume and idempotency wrapper over Stage 14 OrchestrationEngine."""

from __future__ import annotations

from typing import Set

from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_verifier import WorkflowReport


class AutonomousRunner:
    """Extends Stage 14 OrchestrationEngine with idempotent resume."""

    def __init__(self, engine: OrchestrationEngine) -> None:
        self._engine = engine
        self._executed_keys: Set[str] = set()

    def resume_workflow(self, workflow_id: str, idempotency_key: str) -> WorkflowReport:
        if idempotency_key in self._executed_keys:
            wf = self._engine.state.load(workflow_id)
            assert wf is not None
            return self._engine.verifier.verify(wf)
        rep = self._engine.execute(workflow_id)
        if rep.verified:
            self._executed_keys.add(idempotency_key)
        return rep
