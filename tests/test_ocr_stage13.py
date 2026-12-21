"""Tests for Stage 13: OCR Engine."""

import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.ocr_engine import MockOCREngine


class TestOCRStage13(unittest.TestCase):
    def test_mock_ocr_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "shot.png"
            p.write_bytes(b"x")
            res = MockOCREngine("Vanakkam").extract_text(p)
            self.assertEqual(res.text, "Vanakkam")
            self.assertGreater(res.confidence, 0.9)
