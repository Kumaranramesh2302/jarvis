"""Tests for Stage 11: Web Research Engine & Offline Routing."""

import tempfile
import unittest
from pathlib import Path

from jarvis.knowledge.index_manager import KnowledgeIndexManager
from jarvis.knowledge.knowledge_engine import KnowledgeEngine
from jarvis.knowledge.knowledge_errors import ResearchError
from jarvis.knowledge.knowledge_models import SearchResult
from jarvis.knowledge.web_research import MockSearchProvider, WebResearchEngine


class TestResearchStage11(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.index = KnowledgeIndexManager(db_path=Path(self._tmp.name) / "k.db")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_offline_never_fabricates_web_results(self) -> None:
        web = WebResearchEngine(
            provider=MockSearchProvider([SearchResult("T", "https://example.com", "S")]),
            online_enabled=False,
        )
        self.assertEqual(web.search("quantum"), [])

    def test_online_dedup_and_unsafe_url_filtering(self) -> None:
        provider = MockSearchProvider(
            [
                SearchResult("A", "https://example.com/1", "Snippet 1"),
                SearchResult("A dup", "https://example.com/1", "Snippet 1 dup"),
                SearchResult("Bad", "javascript:alert(1)", "XSS"),
            ]
        )
        web = WebResearchEngine(provider=provider, online_enabled=True)
        res = web.search("test")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0].url, "https://example.com/1")

    def test_network_failure_raises_research_error(self) -> None:
        web = WebResearchEngine(provider=MockSearchProvider(fail=True), online_enabled=True)
        with self.assertRaises(ResearchError):
            web.search("test")

    def test_engine_caches_online_results(self) -> None:
        provider = MockSearchProvider([SearchResult("AI", "https://example.com/ai", "AI info")])
        engine = KnowledgeEngine(
            index_manager=self.index,
            web_research=WebResearchEngine(provider=provider, online_enabled=True),
        )
        rep = engine.research("AI info", use_online=True)
        self.assertTrue(rep.online_used)
        self.assertFalse(rep.uncertain)
        self.assertIsNotNone(engine.cache.get("AI info"))
