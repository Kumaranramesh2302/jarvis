import unittest
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator


class TestStage78MultilingualSpeech(unittest.TestCase):
    def test_tamil_english_tanglish_preservation(self):
        orch = ContextualConversationOrchestrator()
        self.assertEqual(orch.detect_style("வணக்கம் ஜார்விஸ்"), "ta")
        self.assertEqual(orch.detect_style("Naalaikku morning reminder set pannu"), "tanglish")
        self.assertEqual(orch.detect_style("Open my calendar"), "en")


if __name__ == "__main__":
    unittest.main()
