"""Parameter-bound human approval manager."""

from __future__ import annotations

import hashlib
import json
from typing import Dict, Tuple

from jarvis.orchestration.workflow_models import WorkflowStep


class ApprovalManager:
    """Binds explicit user approval to exact step tool + parameters."""

    def __init__(self) -> None:
        self._approved: Dict[Tuple[str, str], str] = {}

    @staticmethod
    def _params_hash(step: WorkflowStep) -> str:
        raw = json.dumps(
            {"tool": step.tool_name, "params": step.params},
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def approve(self, workflow_id: str, step: WorkflowStep) -> None:
        self._approved[(workflow_id, step.step_id)] = self._params_hash(step)

    def revoke(self, workflow_id: str, step_id: str) -> None:
        self._approved.pop((workflow_id, step_id), None)

    def is_approved(self, workflow_id: str, step: WorkflowStep) -> bool:
        expected = self._approved.get((workflow_id, step.step_id))
        if expected is None:
            return False
        # Material change to tool or params invalidates prior approval
        return expected == self._params_hash(step)
