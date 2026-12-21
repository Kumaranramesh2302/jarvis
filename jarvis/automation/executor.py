"""Permission-gated action executor with dry-run, idempotency, and audit logging."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Set

from jarvis.automation.registry import ActionRegistry, ActionRisk
from jarvis.intelligence.planner import ExecutionPlan, TaskPlanner, TaskStep

_SECRET_RE = re.compile(
    r"(?:\bsk-[A-Za-z0-9]{12,}\b|\b(?:api_key|password|secret|token)\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


def redact_secrets(text: str) -> str:
    return _SECRET_RE.sub("[REDACTED]", text or "")


class AuditLogger:
    """Append-only JSONL audit logger separate from conversational memory."""

    def __init__(self, log_path: Path | str = "logs/automation_audit.jsonl") -> None:
        self._log_path = Path(log_path)
        self._log_path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def log_path(self) -> Path:
        return self._log_path

    def record(
        self,
        action_id: str,
        operation: str,
        approval_status: str,
        execution_status: str,
        error: Optional[str] = None,
    ) -> None:
        entry = {
            "action_id": action_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": redact_secrets(operation),
            "approval_status": approval_status,
            "execution_status": execution_status,
            "error": redact_secrets(error) if error else None,
        }
        with self._log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


@dataclass(frozen=True)
class ExecutionResult:
    """Result of attempting to execute a whitelisted action."""

    action: str
    success: bool
    output: str
    dry_run: bool = False
    requires_confirmation: bool = False
    error: Optional[str] = None


class ActionExecutor:
    """Executes whitelisted actions with confirmation gates, dry-run, and audit logs."""

    def __init__(
        self,
        registry: Optional[ActionRegistry] = None,
        audit_logger: Optional[AuditLogger] = None,
    ) -> None:
        self._registry = registry or ActionRegistry()
        self._audit = audit_logger or AuditLogger()
        self._executed_keys: Set[str] = set()

    def execute(
        self,
        action_name: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        confirmed: bool = False,
        approval_callback: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
        dry_run: bool = False,
        idempotency_key: Optional[str] = None,
    ) -> ExecutionResult:
        safe_params = params or {}
        action_id = idempotency_key or f"{action_name}:{datetime.now(timezone.utc).timestamp()}"

        if idempotency_key and idempotency_key in self._executed_keys:
            msg = f"Duplicate execution blocked for key '{idempotency_key}'."
            self._audit.record(action_id, action_name, "duplicate", "blocked", msg)
            return ExecutionResult(action=action_name, success=False, output="", error=msg)

        spec = self._registry.get(action_name)
        if spec is None:
            msg = f"Blocked unwhitelisted action: '{action_name}'."
            self._audit.record(action_id, action_name, "rejected", "blocked", msg)
            return ExecutionResult(action=action_name, success=False, output="", error=msg)

        missing = [p for p in spec.required_params if p not in safe_params]
        if missing:
            msg = f"Missing required parameters for '{action_name}': {', '.join(missing)}."
            self._audit.record(action_id, action_name, "invalid_params", "failed", msg)
            return ExecutionResult(action=action_name, success=False, output="", error=msg)

        if dry_run:
            msg = f"[DRY-RUN] Would execute '{action_name}' with params={safe_params}"
            self._audit.record(action_id, action_name, "dry_run", "simulated")
            return ExecutionResult(action=action_name, success=True, output=msg, dry_run=True)

        if spec.risk == ActionRisk.STATE_CHANGING:
            approved = confirmed
            if not approved and approval_callback is not None:
                approved = bool(approval_callback(action_name, safe_params))
            if not approved:
                msg = f"Confirmation required or denied for state-changing action '{action_name}'."
                self._audit.record(action_id, action_name, "denied", "cancelled", msg)
                return ExecutionResult(
                    action=action_name,
                    success=False,
                    output=msg,
                    requires_confirmation=True,
                    error="confirmation_required",
                )

        try:
            output = spec.handler(safe_params, self._registry.workspace_root)
            if idempotency_key:
                self._executed_keys.add(idempotency_key)
            self._audit.record(action_id, action_name, "approved", "success")
            return ExecutionResult(action=action_name, success=True, output=output)
        except Exception as exc:
            self._audit.record(action_id, action_name, "approved", "failed", str(exc))
            return ExecutionResult(
                action=action_name, success=False, output="", error=str(exc)
            )

    def run_plan(
        self,
        planner: TaskPlanner,
        plan: ExecutionPlan,
        step_actions: Dict[int, tuple[str, Dict[str, Any]]],
        *,
        confirmed: bool = False,
        dry_run: bool = False,
    ) -> ExecutionPlan:
        """Execute a TaskPlanner ExecutionPlan using whitelisted actions."""

        def _runner(step: TaskStep) -> str:
            action_name, params = step_actions.get(step.step_id, ("system_info", {}))
            res = self.execute(
                action_name, params, confirmed=confirmed, dry_run=dry_run
            )
            if not res.success:
                raise RuntimeError(res.error or res.output)
            return res.output

        return planner.execute_plan(plan, _runner)
