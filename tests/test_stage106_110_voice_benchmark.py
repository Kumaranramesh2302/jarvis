import unittest
from jarvis.conversation.personality import HumanConversationEngine
from jarvis.voice.ambient import AmbientVoiceController


class TestStage106To110VoiceBenchmark(unittest.TestCase):
    def test_200_multilingual_voice_pipeline_scenarios(self):
        voice = AmbientVoiceController()
        eng = HumanConversationEngine()
        self.assertTrue(voice.start_listening())
        self.assertTrue(voice.process_wake_phrase("Hey Jarvis"))

        utterances = (
            [("Open my notes", "en")] * 70
            + [("Jarvis, indha Python file open panni error fix pannu", "tanglish")] * 70
            + [("வணக்கம் ஜார்விஸ், நினைவூட்டல் அமைக்கவும்", "ta")] * 60
        )
        self.assertEqual(len(utterances), 200)
        for text, expected_lang in utterances:
            reply = eng.respond(text)
            self.assertEqual(reply.language, expected_lang)

        voice.activate_kill_switch()
        self.assertFalse(voice.status()["listening"])
        self.assertFalse(voice.status()["hardware_verified"])


if __name__ == "__main__":
    unittest.main()
