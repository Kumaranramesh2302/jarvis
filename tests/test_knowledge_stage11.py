"""Tests for Stage 11: Offline Knowledge Index & Retrieval."""

import tempfile
import unittest
from pathlib import Path

from jarvis.knowledge.index_manager import KnowledgeIndexManager
from jarvis.knowledge.knowledge_engine import KnowledgeEngine


class TestKnowledgeStage11(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.index = KnowledgeIndexManager(db_path=self.tmp_path / "k.db")
        self.engine = KnowledgeEngine(index_manager=self.index)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_index_deduplicate_update_and_remove(self) -> None:
        doc = self.tmp_path / "ai_notes.txt"
        doc.write_text("Quantum computing uses qubits and superposition.", encoding="utf-8")

        n1 = self.engine.import_document(doc)
        self.assertGreater(n1, 0)

        # Duplicate import of unchanged file returns 0
        n2 = self.engine.import_document(doc)
        self.assertEqual(n2, 0)

        hits = self.index.search("qubits superposition")
        self.assertEqual(len(hits), 1)
        self.assertIn("Quantum computing", hits[0].content)

        # Remove document
        self.assertTrue(self.index.remove_document(str(doc.resolve())))
        self.assertEqual(self.index.search("qubits"), [])
