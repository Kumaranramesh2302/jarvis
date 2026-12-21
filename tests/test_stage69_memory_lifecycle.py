import unittest
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator


class TestStage69MemoryLifecycle(unittest.TestCase):
    def test_topic_update_and_reference_accuracy(self):
        orch = ContextualConversationOrchestrator()
        orch.add_turn("user", "Set up project alpha")
        orch.add_turn("user", "Switch to project beta")
        resolved = orch.resolve_reference("Update that")
        self.assertIn("project beta", resolved)


if __name__ == "__main__":
    unittest.main()
