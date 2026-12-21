"""Workflow planner with cycle and reference validation."""

from __future__ import annotations

import uuid
from typing import Dict, List, Set

from jarvis.orchestration.orchestration_errors import WorkflowValidationError
from jarvis.orchestration.workflow_models import (
    AuthorizationLevel,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)


class WorkflowPlanner:
    """Converts objectives into validated, dependency-ordered workflows."""

    def validate_graph(self, steps: List[WorkflowStep]) -> None:
        ids = {s.step_id for s in steps}
        if len(ids) != len(steps):
            raise WorkflowValidationError("Duplicate step_id detected in workflow.")

        adj: Dict[str, List[str]] = {}
        for s in steps:
            for dep in s.depends_on:
                if dep not in ids:
                    raise WorkflowValidationError(
                        f"Step '{s.step_id}' depends on unknown step '{dep}'."
                    )
            adj[s.step_id] = list(s.depends_on)

        visiting: Set[str] = set()
        visited: Set[str] = set()

        def _dfs(node: str) -> None:
            if node in visiting:
                raise WorkflowValidationError(
                    f"Circular dependency detected involving '{node}'."
                )
            if node in visited:
                return
            visiting.add(node)
            for dep in adj[node]:
                _dfs(dep)
            visiting.remove(node)
            visited.add(node)

        for sid in ids:
            _dfs(sid)

    def create_workflow(self, objective: str, steps: List[WorkflowStep]) -> Workflow:
        self.validate_graph(steps)
        needs_approval = any(
            s.auth_level == AuthorizationLevel.CONFIRM_REQUIRED for s in steps
        )
        status = (
            WorkflowStatus.AWAITING_APPROVAL if needs_approval else WorkflowStatus.READY
        )
        return Workflow(
            workflow_id=f"wf-{uuid.uuid4().hex[:8]}",
            objective=objective.strip(),
            steps=steps,
            status=status,
        )
