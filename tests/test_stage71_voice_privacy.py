import unittest
from jarvis.voice.ambient import AmbientVoiceController


class TestStage71VoicePrivacy(unittest.TestCase):
    def test_privacy_defaults_and_kill_switch(self):
        ctrl = AmbientVoiceController()
        st = ctrl.status()
        self.assertFalse(st["listening"])
        self.assertFalse(st["hardware_verified"])
        ctrl.start_listening()
        ctrl.activate_kill_switch()
        self.assertFalse(ctrl.status()["listening"])
        self.assertTrue(ctrl.status()["muted"])


if __name__ == "__main__":
    unittest.main()
