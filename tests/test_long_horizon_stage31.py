"""Tests for Stage 31: Long-Horizon Intelligent Execution."""

import tempfile
import unittest
from pathlib import Path

from jarvis.goals.long_horizon import AutonomyLevel, LongHorizonPlanner
from jarvis.personal_intelligence.goal_manager import GoalManager


class TestLongHorizonStage31(unittest.TestCase):
    def test_goal_decomposition_and_risk_assessment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gm = GoalManager(Path(tmp) / "p.db")
            g = gm.create_goal("Complete project in 30 days")
            planner = LongHorizonPlanner(gm)
            plan = planner.build_plan(g.id, ["Design", "Implement", "Test"], AutonomyLevel.EXECUTE_APPROVED)
            self.assertEqual(len(plan.milestones), 3)

            updated = gm.get_goal(g.id)
            risk = planner.assess_risk(updated)
            self.assertTrue(risk.at_risk)
