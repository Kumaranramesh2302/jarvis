"""Tests for Stage 6 Red Futuristic Homepage, real pitch/RMS telemetry, and robot/orb helpers."""

from __future__ import annotations

import math
import unittest

import numpy as np

from jarvis.desktop.audio_visualizer import (
    PALETTE,
    AudioTelemetryTracker,
    estimate_pitch_hz,
    time_based_greeting,
)
from jarvis.voice.hands_free import HandsFreeVoiceService


def _sine_int16(freq_hz: float, amp: int = 8000, n: int = 2400, sr: int = 16000) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / sr
    return (amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.int16)


class TestStage6UIAudio(unittest.TestCase):
    def test_pitch_estimator_distinguishes_low_and_high_pitch_and_silence(self) -> None:
        low_hz = estimate_pitch_hz(_sine_int16(120.0), sample_rate=16000)
        high_hz = estimate_pitch_hz(_sine_int16(320.0), sample_rate=16000)
        silence_hz = estimate_pitch_hz(np.zeros(2400, dtype=np.int16), sample_rate=16000)

        self.assertGreater(low_hz, 100.0)
        self.assertLess(low_hz, 145.0)
        self.assertGreater(high_hz, 290.0)
        self.assertLess(high_hz, 350.0)
        self.assertEqual(silence_hz, 0.0)

    def test_telemetry_tracker_differentiates_loud_soft_and_pitch(self) -> None:
        tr = AudioTelemetryTracker(alpha=0.8)
        soft = tr.update_from_pcm(_sine_int16(120.0, amp=1200), source="mic")
        tr2 = AudioTelemetryTracker(alpha=0.8)
        loud = tr2.update_from_pcm(_sine_int16(320.0, amp=12000), source="mic")

        self.assertGreater(loud.rms, soft.rms * 3.0)
        self.assertGreater(loud.pitch_norm, soft.pitch_norm)
        self.assertEqual(loud.source, "mic")

    def test_red_futuristic_palette_and_dynamic_greeting(self) -> None:
        self.assertEqual(PALETTE["bg"], "#080609")
        self.assertEqual(PALETTE["crimson"], "#FF1744")
        self.assertEqual(PALETTE["cyan"], "#22D3EE")
        self.assertEqual(PALETTE["violet"], "#A855F7")
        self.assertEqual(time_based_greeting(8), "GOOD MORNING")
        self.assertEqual(time_based_greeting(14), "GOOD AFTERNOON")
        self.assertEqual(time_based_greeting(20), "GOOD EVENING")

    def test_hands_free_service_exposes_telemetry_tracker(self) -> None:
        svc = HandsFreeVoiceService()
        self.assertIsNotNone(svc.telemetry)


if __name__ == "__main__":
    unittest.main()
