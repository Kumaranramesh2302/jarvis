import unittest
from jarvis.conversation.personality import HumanConversationEngine, ToneMode


class TestStage101To102Conversation(unittest.TestCase):
    def test_multi_turn_reference_and_personality(self):
        eng = HumanConversationEngine()
        r1 = eng.respond("Hey Jarvis, enna da panra?")
        self.assertEqual(r1.language, "tanglish")
        self.assertIn("mission", r1.text.lower())

        eng.personality.set_tone(ToneMode.PROFESSIONAL)
        r2 = eng.respond("There is a critical error in my script")
        self.assertNotIn("mission", r2.text.lower())

        r3 = eng.respond("ok")
        self.assertTrue(r3.clarification_needed)


if __name__ == "__main__":
    unittest.main()
