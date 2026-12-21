"""Structured multi-step TaskPlanner with dependency tracking and failure recovery."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, List, Optional


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class TaskStep:
    """A single step in an execution plan."""

    step_id: int
    description: str
    depends_on: List[int] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[str] = None
    error: Optional[str] = None


@dataclass
class ExecutionPlan:
    """Ordered plan of dependent task steps."""

    goal: str
    steps: List[TaskStep]
    active_project: Optional[str] = None

    def get_step(self, step_id: int) -> Optional[TaskStep]:
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None

    def dependencies_met(self, step: TaskStep) -> bool:
        for dep_id in step.depends_on:
            dep = self.get_step(dep_id)
            if dep is None or dep.status != TaskStatus.COMPLETED:
                return False
        return True

    def is_complete(self) -> bool:
        return bool(self.steps) and all(
            s.status == TaskStatus.COMPLETED for s in self.steps
        )


class TaskPlanner:
    """Decomposes complex requests into verifiable, dependency-ordered steps."""

    _SPLIT_RE = re.compile(r"\b(?:and\s+then|then|after\s+that)\b|,", re.IGNORECASE)

    def create_plan(
        self, goal: str, active_project: Optional[str] = None
    ) -> ExecutionPlan:
        raw_parts = [p.strip(" .") for p in self._SPLIT_RE.split(goal or "") if p.strip(" .")]
        if len(raw_parts) <= 1:
            raw_parts = [
                f"Analyze requirements for: {goal.strip()}",
                f"Execute and verify: {goal.strip()}",
            ]

        steps: List[TaskStep] = []
        for idx, part in enumerate(raw_parts, start=1):
            deps = [idx - 1] if idx > 1 else []
            steps.append(TaskStep(step_id=idx, description=part, depends_on=deps))

        return ExecutionPlan(goal=goal, steps=steps, active_project=active_project)

    def execute_plan(
        self,
        plan: ExecutionPlan,
        runner: Callable[[TaskStep], str],
    ) -> ExecutionPlan:
        """Execute steps in dependency order; halt dependents on failure."""
        for step in plan.steps:
            if not plan.dependencies_met(step):
                step.status = TaskStatus.FAILED
                step.error = "Blocked by failed or incomplete dependency."
                continue

            step.status = TaskStatus.RUNNING
            try:
                output = runner(step)
                if not output:
                    raise RuntimeError("Step verification failed: empty output.")
                step.result = output
                step.status = TaskStatus.COMPLETED
            except Exception as exc:
                step.status = TaskStatus.FAILED
                step.error = str(exc)

        return plan
