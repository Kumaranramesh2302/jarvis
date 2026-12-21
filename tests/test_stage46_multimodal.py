"""Tests for Stage 46: Advanced Multimodal Intelligence."""

import tempfile
import unittest
from pathlib import Path

from jarvis.multimodal.multimodal_reasoning import MultimodalReasoner


class TestStage46Multimodal(unittest.TestCase):
    def test_multimodal_document_reasoning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "spec.md"
            doc.write_text("# Spec\nJARVIS offline-first.", encoding="utf-8")
            out = MultimodalReasoner().reason("Summarize", doc_paths=[doc])
            self.assertEqual(out["sources"], ["spec.md"])
            self.assertTrue(len(out["evidence"]) == 1)
