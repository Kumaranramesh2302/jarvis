import unittest
from jarvis.voice.ambient import AmbientVoiceController


class TestStage60Voice(unittest.TestCase):
    def test_mute_and_kill_switch_override_wake_word(self):
        ctrl = AmbientVoiceController()
        self.assertTrue(ctrl.start_listening())
        self.assertTrue(ctrl.process_wake_phrase("Hey Jarvis, open notes"))

        ctrl.mute()
        self.assertFalse(ctrl.start_listening())
        self.assertFalse(ctrl.process_wake_phrase("Hey Jarvis"))

        ctrl.unmute()
        ctrl.activate_kill_switch()
        self.assertFalse(ctrl.start_listening())
        self.assertFalse(ctrl.status()["hardware_verified"])


if __name__ == "__main__":
    unittest.main()
