"""Tests for Stage 13: Document Understanding."""

import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.multimodal_engine import MultimodalEngine


class TestDocumentUnderstandingStage13(unittest.TestCase):
    def test_document_extraction_reuses_stage11_parser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "physics.md"
            doc.write_text("# Physics\nForce equals mass times acceleration.", encoding="utf-8")
            res = MultimodalEngine().process_document(doc, "Summarize")
            self.assertIn("Force equals mass", res.extracted_text)
            self.assertFalse(res.uncertain)
