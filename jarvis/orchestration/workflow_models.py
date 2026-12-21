"""Workflow, step, status, and authorization models (Stage 14)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Any, Dict, List, Optional


class WorkflowStatus(str, Enum):
    DRAFT = "draft"
    AWAITING_APPROVAL = "awaiting_approval"
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AuthorizationLevel(IntEnum):
    READ_ONLY = 1
    REVERSIBLE = 2
    CONFIRM_REQUIRED = 3


@dataclass
class WorkflowStep:
    step_id: str
    title: str
    tool_name: str
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    auth_level: AuthorizationLevel = AuthorizationLevel.READ_ONLY
    retryable: bool = False
    idempotent: bool = True
    max_retries: int = 0
    attempts: int = 0
    status: str = "pending"  # pending | completed | failed | skipped | waiting
    output: Optional[str] = None
    error: Optional[str] = None


@dataclass
class Workflow:
    workflow_id: str
    objective: str
    steps: List[WorkflowStep]
    status: WorkflowStatus = WorkflowStatus.DRAFT
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def progress_percent(self) -> float:
        if not self.steps:
            return 0.0
        done = sum(1 for s in self.steps if s.status == "completed")
        return round((done / len(self.steps)) * 100.0, 1)
