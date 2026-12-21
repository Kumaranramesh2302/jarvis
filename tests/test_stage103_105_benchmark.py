import unittest
from jarvis.conversation.personality import HumanConversationEngine


class TestStage103To105Benchmark(unittest.TestCase):
    def test_150_multilingual_conversation_scenarios(self):
        eng = HumanConversationEngine()
        eng.remember_fact("project", "JARVIS")
        samples = (
            [("What is my project?", "en", "question")] * 50
            + [("Intha Python code la error irukka?", "tanglish", "question")] * 50
            + [("வணக்கம் ஜார்விஸ், இன்று என்ன வேலை?", "ta", "question")] * 50
        )
        self.assertEqual(len(samples), 150)
        for text, expected_lang, expected_intent in samples:
            reply = eng.respond(text)
            self.assertEqual(reply.language, expected_lang)
            self.assertEqual(reply.intent, expected_intent)
        self.assertTrue(eng.forget_fact("project"))
        self.assertFalse(eng.forget_fact("project"))


if __name__ == "__main__":
    unittest.main()
