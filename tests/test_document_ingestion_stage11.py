"""Tests for Stage 11: Multi-Format Document Ingestion."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from jarvis.knowledge.document_parser import DocumentParser
from jarvis.knowledge.knowledge_errors import DocumentParseError


class TestDocumentIngestionStage11(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.parser = DocumentParser()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_txt_md_json_csv_parsing(self) -> None:
        txt = self.tmp_path / "a.txt"
        txt.write_text("Hello Tamil & English", encoding="utf-8")
        self.assertIn("Hello", self.parser.parse(txt))

        md = self.tmp_path / "b.md"
        md.write_text("# Heading\nBody", encoding="utf-8")
        self.assertIn("Heading", self.parser.parse(md))

        js = self.tmp_path / "c.json"
        js.write_text(json.dumps({"key": "value"}), encoding="utf-8")
        self.assertIn("value", self.parser.parse(js))

        csv_f = self.tmp_path / "d.csv"
        csv_f.write_text("col1,col2\n1,2\n", encoding="utf-8")
        self.assertIn("col1 | col2", self.parser.parse(csv_f))

    def test_docx_and_malformed_rejection(self) -> None:
        docx_f = self.tmp_path / "e.docx"
        with zipfile.ZipFile(docx_f, "w") as zf:
            zf.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body><w:p><w:r><w:t>Docx Content</w:t></w:r></w:p></w:body></w:document>",
            )
        self.assertEqual(self.parser.parse(docx_f), "Docx Content")

        bad_json = self.tmp_path / "bad.json"
        bad_json.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(DocumentParseError):
            self.parser.parse(bad_json)
