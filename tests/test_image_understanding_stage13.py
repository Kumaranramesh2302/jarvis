"""Tests for Stage 13: Image Understanding & Vision Providers."""

import struct
import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.multimodal_engine import MultimodalEngine
from jarvis.multimodal.multimodal_errors import VisionProviderError
from jarvis.multimodal.ocr_engine import MockOCREngine
from jarvis.multimodal.vision_provider import OnlineVisionProvider


class TestImageUnderstandingStage13(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.img = Path(self._tmp.name) / "diag.png"
        self.img.write_bytes(
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 64, 64) + b"\x08\x02\x00\x00\x00"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_mock_vision_and_ocr(self) -> None:
        engine = MultimodalEngine(ocr=MockOCREngine("SyntaxError: invalid syntax"))
        res = engine.process_image(self.img, "What error is shown?")
        self.assertIn("SyntaxError", res.summary)
        self.assertFalse(res.uncertain)

    def test_online_vision_blocked_when_offline(self) -> None:
        engine = MultimodalEngine(vision=OnlineVisionProvider(api_key="sk-test", allow_online=False))
        with self.assertRaises(VisionProviderError):
            engine.process_image(self.img, "Explain")
