"""Tests for Stage 11: Citation Validation & Hallucination Reduction."""

import unittest

from jarvis.knowledge.citation_validator import CitationValidator
from jarvis.knowledge.knowledge_models import Citation


class TestCitationsStage11(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = CitationValidator()

    def test_missing_citations_flagged(self) -> None:
        ok, issues = self.validator.validate([])
        self.assertFalse(ok)
        self.assertTrue(len(issues) > 0)

    def test_invalid_url_rejected(self) -> None:
        ok, _ = self.validator.validate(
            [Citation("Bad", "ftp://unsafe.local/x", "snippet")]
        )
        self.assertFalse(ok)

    def test_valid_local_and_web_citations_pass(self) -> None:
        ok, issues = self.validator.validate(
            [
                Citation("Notes", "d:/JARVIS/notes.txt", "local_document"),
                Citation("Docs", "https://docs.python.org/3/", "full_page"),
            ]
        )
        self.assertTrue(ok)
        self.assertEqual(issues, [])
