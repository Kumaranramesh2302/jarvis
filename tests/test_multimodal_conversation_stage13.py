"""Tests for Stage 13: Multimodal Conversation Context."""

import struct
import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.multimodal_engine import MultimodalEngine
from jarvis.multimodal.ocr_engine import MockOCREngine


class TestMultimodalConversationStage13(unittest.TestCase):
    def test_temporary_media_context_and_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "chart.png"
            img.write_bytes(
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 10, 10) + b"\x08\x02\x00\x00\x00"
            )
            engine = MultimodalEngine(ocr=MockOCREngine("Q1 Revenue: 100"))
            engine.process_image(img, "Indha chart explain pannu")
            self.assertEqual(len(engine.context), 1)
            self.assertIn("Q1 Revenue", engine.context.latest().analysis.extracted_text)

            engine.clear_session_media()
            self.assertEqual(len(engine.context), 0)
