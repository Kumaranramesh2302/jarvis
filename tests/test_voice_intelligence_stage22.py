"""Automated tests for Stage 22: Natural Real-Time Voice Intelligence."""

import unittest

from jarvis.voice_intelligence.voice_session import (
    InterruptionManager,
    PronunciationManager,
    TurnDetector,
)


class TestVoiceIntelligenceStage22(unittest.TestCase):
    def test_turn_detection_interruption_and_pronunciation(self) -> None:
        td = TurnDetector()
        self.assertTrue(td.is_turn_complete("Explain AI?", 100))
        self.assertFalse(td.is_turn_complete("Explain AI", 200))
        self.assertTrue(td.is_turn_complete("Explain AI", 800))

        im = InterruptionManager()
        d1 = im.evaluate("Wait, simple-ah sollu.")
        self.assertTrue(d1.stop_speech)
        self.assertFalse(d1.cancel_workflow)

        pm = PronunciationManager()
        self.assertEqual(pm.prepare_for_speech("Use JSON API"), "Use Jason A P I")
