"""Long-horizon goal decomposition and progress intelligence (Stage 31)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List

from jarvis.personal_intelligence.goal_manager import Goal, GoalManager


class AutonomyLevel(str, Enum):
    OBSERVE_ONLY = "observe_only"
    SUGGEST = "suggest"
    EXECUTE_APPROVED = "execute_approved"
    EXECUTE_LOW_RISK = "execute_low_risk"


@dataclass(frozen=True)
class LongHorizonPlan:
    goal_id: int
    milestones: List[str]
    autonomy: AutonomyLevel
    at_risk: bool = False
    risk_reason: str = ""


class LongHorizonPlanner:
    """Decomposes long-horizon goals into milestones and detects risks."""

    def __init__(self, goal_manager: GoalManager) -> None:
        self._goals = goal_manager

    def build_plan(
        self,
        goal_id: int,
        milestones: List[str],
        autonomy: AutonomyLevel = AutonomyLevel.EXECUTE_APPROVED,
    ) -> LongHorizonPlan:
        g = self._goals.get_goal(goal_id)
        if g is None:
            raise ValueError(f"Goal {goal_id} not found.")
        for ms in milestones:
            if ms not in g.milestones:
                self._goals.add_milestone(goal_id, ms)
        return LongHorizonPlan(goal_id=goal_id, milestones=milestones, autonomy=autonomy)

    def assess_risk(self, goal: Goal) -> LongHorizonPlan:
        at_risk = bool(goal.milestones) and goal.progress_percent < 50.0
        reason = "Progress below 50% with remaining milestones." if at_risk else ""
        return LongHorizonPlan(
            goal_id=goal.id,
            milestones=goal.milestones,
            autonomy=AutonomyLevel.SUGGEST,
            at_risk=at_risk,
            risk_reason=reason,
        )
