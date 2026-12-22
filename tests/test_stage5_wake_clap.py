"""Stage 5 tests for Wake Word & Clap Activation."""

from __future__ import annotations

import math
import struct
import time
import unittest

from unittest.mock import MagicMock, patch

from jarvis.voice.clap_detector import ClapDetector
from jarvis.voice.hands_free import HandsFreeVoiceService, VoiceState, normalize_language_code
from jarvis.voice.wake_word import LocalWakeWordDetector


def _make_clap_frame(peak: int = 24000, n: int = 400) -> bytes:
    samples = [0] * n
    samples[n // 2] = peak
    samples[n // 2 + 1] = -peak // 2
    return struct.pack(f"<{n}h", *samples)


def _make_speech_like_frame(amp: int = 20000, n: int = 400) -> bytes:
    samples = [int(amp * math.sin(2 * math.pi * i / 20)) for i in range(n)]
    return struct.pack(f"<{n}h", *samples)


class TestStage5WakeAndClap(unittest.TestCase):
    def test_wake_word_variants_and_false_activation(self) -> None:
        det = LocalWakeWordDetector(cooldown_seconds=0.05, sensitivity=0.7)
        for phrase in ("Hey Jarvis", "hi jarvis", "Jarvis open Chrome", "hey jarves"):
            res = det.detect_text(phrase)
            self.assertTrue(res.detected, f"Expected detection for {phrase!r}")
            time.sleep(0.1)

        self.assertFalse(det.detect_text("open chrome please").detected)

    def test_wake_word_sensitivity_cooldown_mute_and_tts(self) -> None:
        det = LocalWakeWordDetector(cooldown_seconds=1.0, sensitivity=0.2)
        self.assertFalse(det.detect_text("Jarvis").detected)
        self.assertTrue(det.detect_text("Hey Jarvis").detected)
        # Cooldown blocks repeat trigger
        self.assertEqual(det.detect_text("Hey Jarvis").source, "cooldown")
        det.set_tts_active(True)
        self.assertEqual(det.detect_text("Hey Jarvis").source, "muted")

    def test_clap_detection_distinguishes_noise_and_clicks(self) -> None:
        det = ClapDetector(enabled=True, sensitivity=0.7, debounce_seconds=0.05)
        self.assertTrue(det.process_frame(_make_clap_frame(peak=24000)).detected)
        # Immediate repeat blocked by debounce
        self.assertEqual(det.process_frame(_make_clap_frame(peak=24000)).reason, "debounce")
        time.sleep(0.1)
        # Quiet keyboard click rejected
        click = det.process_frame(_make_clap_frame(peak=3000))
        self.assertFalse(click.detected)
        self.assertEqual(click.reason, "below_peak")
        # Sustained speech/sine wave rejected by crest factor
        speech = det.process_frame(_make_speech_like_frame(amp=22000))
        self.assertFalse(speech.detected)
        self.assertEqual(speech.reason, "low_crest")

    def test_clap_disable_tts_and_double_clap(self) -> None:
        det = ClapDetector(enabled=False)
        self.assertEqual(det.process_frame(_make_clap_frame()).reason, "disabled")
        det.enabled = True
        det.set_tts_active(True)
        self.assertEqual(det.process_frame(_make_clap_frame()).reason, "tts_suppressed")

        dbl = ClapDetector(required_claps=2, debounce_seconds=0.0, double_clap_window_s=1.0)
        first = dbl.process_frame(_make_clap_frame())
        self.assertFalse(first.detected)
        self.assertEqual(first.reason, "awaiting_second")
        second = dbl.process_frame(_make_clap_frame())
        self.assertTrue(second.detected)
        self.assertEqual(second.reason, "clap")

    def test_language_normalization_and_error_logging(self) -> None:
        self.assertEqual(normalize_language_code("tamil"), "ta-IN")
        self.assertEqual(normalize_language_code("en"), "en-IN")
        self.assertEqual(normalize_language_code("tanglish"), "en-IN")
        svc = HandsFreeVoiceService()
        self.assertEqual(svc.state, VoiceState.IDLE)
        self.assertIsNone(svc.last_error)

    def test_voice_barge_in_interrupts_active_tts(self) -> None:
        import numpy as np

        svc = HandsFreeVoiceService()
        fake_proc = MagicMock()
        fake_proc.poll.return_value = None

        fake_stream = MagicMock()
        fake_stream.read.return_value = (np.full((2400, 1), 1500, dtype=np.int16), False)
        fake_ctx = MagicMock()
        fake_ctx.__enter__.return_value = fake_stream
        fake_ctx.__exit__.return_value = False

        with (
            patch("subprocess.Popen", return_value=fake_proc),
            patch("sounddevice.InputStream", return_value=fake_ctx),
        ):
            interrupted = svc.speak("Long response here", enable_barge_in=True, barge_in_threshold=900)

        self.assertTrue(interrupted)
        fake_proc.terminate.assert_called_once()
        self.assertIn("tts_start_ms", svc.last_timings)
        self.assertIn("tts_total_ms", svc.last_timings)


if __name__ == "__main__":
    unittest.main()
