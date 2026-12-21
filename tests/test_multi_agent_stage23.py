"""Automated tests for Stage 23: Multi-Agent Collaboration."""

import unittest

from jarvis.multi_agent.multi_agent_engine import MultiAgentCoordinator, SpecialistSpec


class TestMultiAgentStage23(unittest.TestCase):
    def test_registration_limits_delegation_and_conflict_detection(self) -> None:
        coord = MultiAgentCoordinator(max_agents=2)
        coord.register(SpecialistSpec("research", "Research", ("search",)), lambda t: "Fact A")
        coord.register(SpecialistSpec("coding", "Coding", ("analyze",)), lambda t: "Fact B")

        with self.assertRaises(RuntimeError):
            coord.register(SpecialistSpec("extra", "Extra", ("x",)), lambda t: "x")

        r1 = coord.delegate("research", "check")
        r2 = coord.delegate("coding", "check")
        syn = coord.synthesize([r1, r2])
        self.assertTrue(syn["conflict_detected"])
        self.assertEqual(syn["agents_used"], ["research", "coding"])
