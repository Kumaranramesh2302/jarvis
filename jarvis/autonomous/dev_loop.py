"""Stage 140: Controlled Autonomous Development Loop (PLAN -> IMPLEMENT -> TEST -> AUDIT -> REPORT -> NEXT TASK)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from jarvis.autonomous.manager import AutonomousExecutionManager


class DevPhase(str, Enum):
    PLAN = "PLAN"
    IMPLEMENT = "IMPLEMENT"
    TEST = "TEST"
    AUDIT = "AUDIT"
    REPORT = "REPORT"
    NEXT_TASK = "NEXT_TASK"


@dataclass
class DevSessionResult:
    job_id: str
    objective: str
    completed_phases: List[str] = field(default_factory=list)
    test_passed: bool = False
    audit_notes: List[str] = field(default_factory=list)
    next_instruction: Optional[str] = None
    status: str = "completed"
    finished_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class AutonomousDevLoop:
    """Bounded, checkpointed autonomous software development orchestrator."""

    def __init__(
        self,
        manager: AutonomousExecutionManager,
        session_budget_minutes: int = 25,
    ) -> None:
        self._manager = manager
        self.session_budget_minutes = max(5, min(30, session_budget_minutes))

    def run_cycle(
        self,
        objective: str,
        *,
        planner: Callable[[str], List[str]],
        implementer: Callable[[List[str]], Dict[str, Any]],
        tester: Callable[[], bool],
        auditor: Callable[[Dict[str, Any], bool], List[str]],
        reporter: Optional[Callable[[DevSessionResult], Optional[str]]] = None,
    ) -> DevSessionResult:
        job = self._manager.create_job(name=f"dev:{objective[:40]}")
        phases: List[str] = []

        # 1. PLAN
        tasks = planner(objective)
        phases.append(DevPhase.PLAN.value)
        self._manager.save_checkpoint(
            job.job_id, {"phase": DevPhase.PLAN.value, "tasks": tasks}
        )

        # 2. IMPLEMENT
        impl_info = implementer(tasks)
        phases.append(DevPhase.IMPLEMENT.value)
        self._manager.save_checkpoint(
            job.job_id,
            {"phase": DevPhase.IMPLEMENT.value, "impl": impl_info},
        )

        # 3. TEST
        passed = tester()
        phases.append(DevPhase.TEST.value)
        self._manager.save_checkpoint(
            job.job_id, {"phase": DevPhase.TEST.value, "passed": passed}
        )

        # 4. AUDIT
        notes = auditor(impl_info, passed)
        phases.append(DevPhase.AUDIT.value)
        self._manager.save_checkpoint(
            job.job_id, {"phase": DevPhase.AUDIT.value, "notes": notes}
        )

        # 5. REPORT & 6. NEXT_TASK
        result = DevSessionResult(
            job_id=job.job_id,
            objective=objective,
            completed_phases=phases,
            test_passed=passed,
            audit_notes=notes,
            status="completed" if passed else "needs_attention",
        )
        if reporter is not None:
            result.next_instruction = reporter(result)
        phases.append(DevPhase.REPORT.value)
        phases.append(DevPhase.NEXT_TASK.value)
        self._manager.save_checkpoint(
            job.job_id,
            {
                "phase": DevPhase.NEXT_TASK.value,
                "next_instruction": result.next_instruction,
                "status": result.status,
            },
        )
        return result
