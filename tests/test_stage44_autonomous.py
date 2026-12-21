"""Tests for Stage 44: Unified Autonomous Agent Runtime."""

import tempfile
import unittest
from pathlib import Path

from jarvis.autonomous_execution.unified_runtime import UnifiedAgentRuntime
from jarvis.orchestration.orchestration_engine import OrchestrationEngine
from jarvis.orchestration.workflow_models import WorkflowStep
from jarvis.orchestration.workflow_state import WorkflowStateStore
from jarvis.security.permission_governance import RiskLevel


class TestStage44Autonomous(unittest.TestCase):
    def test_governance_and_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = OrchestrationEngine(state_store=WorkflowStateStore(Path(tmp) / "wf.db"))
            rt = UnifiedAgentRuntime(eng)

            with self.assertRaises(PermissionError):
                rt.execute_goal("High risk", [WorkflowStep("s1", "Sys", "system_info")], "k1", risk=RiskLevel.HIGH, confirmed=False)

            rep = rt.execute_goal("Low risk", [WorkflowStep("s1", "Sys", "system_info")], "k2", risk=RiskLevel.LOW)
            self.assertTrue(rep.verified)
