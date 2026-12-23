"""Stage 6 tests for idle clap lifecycle, __CLAP__ sentinel routing, and warm SAPI interruption."""

from __future__ import annotations

from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from jarvis.voice.hands_free import HandsFreeVoiceService, VoiceState


class TestStage6AudioLifecycle(unittest.TestCase):
    def test_idle_clap_returns_sentinel_from_listen_and_transcribe(self) -> None:
        svc = HandsFreeVoiceService()
        svc.clap_detector.enabled = True
        svc.clap_detector.set_tts_active(False)

        clap_samples = np.zeros((2400, 1), dtype=np.int16)
        clap_samples[1200, 0] = 24000
        clap_samples[1201, 0] = -12000

        fake_stream = MagicMock()
        fake_stream.read.return_value = (clap_samples, False)
        fake_ctx = MagicMock()
        fake_ctx.__enter__.return_value = fake_stream
        fake_ctx.__exit__.return_value = False

        with patch("sounddevice.InputStream", return_value=fake_ctx):
            result = svc.listen_and_transcribe(duration_s=0.5, max_duration_s=0.5)

        self.assertEqual(result, "__CLAP__")

    def test_interrupt_terminates_warm_sapi_worker_when_speaking(self) -> None:
        svc = HandsFreeVoiceService()
        fake_worker = MagicMock()
        fake_worker.poll.return_value = None
        svc._sapi_worker = fake_worker
        svc.state = VoiceState.SPEAKING

        svc.interrupt()

        fake_worker.terminate.assert_called_once()
        self.assertIsNone(svc._sapi_worker)
        self.assertEqual(svc.state, VoiceState.INTERRUPTED)

    def test_desktop_agent_handles_clap_stop_and_shutdown_tts(self) -> None:
        src = (
            Path(__file__).resolve().parent.parent
            / "jarvis"
            / "desktop"
            / "desktop_agent.py"
        ).read_text(encoding="utf-8")

        self.assertIn('if cleaned == "__CLAP__":', src)
        self.assertIn('self.voice.shutdown_tts()', src)
        stop_idx = src.index('if cleaned.lower() in ("stop", "jarvis stop", "be quiet", "quiet"):')
        gemini_idx = src.index("self.state.hub.brain.respond(cleaned)")
        self.assertLess(stop_idx, gemini_idx)


if __name__ == "__main__":
    unittest.main()
