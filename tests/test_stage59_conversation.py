import unittest
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator


class TestStage59Conversation(unittest.TestCase):
    def test_multilingual_turn_and_reference_resolution(self):
        orch = ContextualConversationOrchestrator()
        t1 = orch.add_turn("user", "Intha Python code la error irukka?")
        self.assertEqual(t1.language, "tanglish")

        resolved = orch.resolve_reference("Idha fix pannu")
        self.assertIn("[context:", resolved)

        t2 = orch.add_turn("user", "வணக்கம் நண்பா")
        self.assertEqual(t2.language, "ta")
        self.assertEqual(orch.get_state()["preferred_language"], "ta")


if __name__ == "__main__":
    unittest.main()
