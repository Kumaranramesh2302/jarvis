"""Tests for Stage 53: Hybrid Knowledge Search."""

import tempfile
import unittest
from pathlib import Path

from jarvis.knowledge.hybrid_search import HybridKnowledgeSearch
from jarvis.knowledge.index_manager import KnowledgeIndexManager
from jarvis.knowledge.knowledge_engine import KnowledgeEngine


class TestStage53Knowledge(unittest.TestCase):
    def test_hybrid_local_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            idx = KnowledgeIndexManager(Path(tmp) / "k.db")
            eng = KnowledgeEngine(index_manager=idx)
            doc = Path(tmp) / "note.txt"
            doc.write_text("Hybrid search combines keyword and local index.", encoding="utf-8")
            eng.import_document(doc)
            rep = HybridKnowledgeSearch(eng).search("keyword index")
            self.assertFalse(rep.uncertain)
            self.assertEqual(len(rep.citations), 1)
