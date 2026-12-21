"""Tests for Stage 14: Agent Coordinator."""

import unittest

from jarvis.orchestration.agent_coordinator import AgentCoordinator
from jarvis.orchestration.orchestration_errors import WorkflowExecutionError


class TestAgentCoordinatorStage14(unittest.TestCase):
    def test_unregistered_tool_rejected(self) -> None:
        coord = AgentCoordinator()
        with self.assertRaises(WorkflowExecutionError):
            coord.execute_tool("arbitrary_shell", {})
