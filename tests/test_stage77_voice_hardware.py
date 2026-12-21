import unittest
from jarvis.voice.hardware.manager import AudioDevice, WindowsAudioDeviceManager


class TestStage77VoiceHardware(unittest.TestCase):
    def test_device_selection_requires_authorization_and_handles_disconnect(self):
        mgr = WindowsAudioDeviceManager()
        mgr.register_device(AudioDevice("mic_1", "USB Mic", "input"))
        self.assertFalse(mgr.select_input("mic_1", listening_authorized=False))
        self.assertTrue(mgr.select_input("mic_1", listening_authorized=True))
        mgr.mark_disconnected("mic_1")
        self.assertEqual(mgr.active_input_id, "")
        self.assertFalse(mgr.hardware_verified)


if __name__ == "__main__":
    unittest.main()
