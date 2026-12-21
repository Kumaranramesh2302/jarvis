"""Unified KnowledgeEngine coordinating local index, web research, cache, and citations."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from jarvis.knowledge.citation_validator import CitationValidator
from jarvis.knowledge.document_parser import DocumentParser
from jarvis.knowledge.index_manager import KnowledgeIndexManager
from jarvis.knowledge.knowledge_cache import ResearchCache
from jarvis.knowledge.knowledge_models import Citation, ResearchReport
from jarvis.knowledge.web_research import WebResearchEngine


class KnowledgeEngine:
    """Offline-first knowledge and research engine for JARVIS."""

    def __init__(
        self,
        index_manager: Optional[KnowledgeIndexManager] = None,
        web_research: Optional[WebResearchEngine] = None,
        cache: Optional[ResearchCache] = None,
        parser: Optional[DocumentParser] = None,
        validator: Optional[CitationValidator] = None,
    ) -> None:
        self.index = index_manager or KnowledgeIndexManager()
        self.web = web_research or WebResearchEngine(online_enabled=False)
        self.cache = cache or ResearchCache()
        self.parser = parser or DocumentParser()
        self.validator = validator or CitationValidator()

    def import_document(self, path: Path, title: Optional[str] = None) -> int:
        """Parse and index a user-approved local document."""
        text = self.parser.parse(path)
        return self.index.index_document(
            title=title or path.name,
            source_path=str(path.resolve()),
            text=text,
        )

    def research(self, query: str, use_online: bool = False) -> ResearchReport:
        """Search local knowledge first, then optional online research, with citation validation."""
        local_hits = self.index.search(query, top_k=3)
        citations: List[Citation] = [
            Citation(
                source_label=f"{h.title} (chunk {h.chunk_index})",
                reference=h.source_path,
                evidence_type="local_document",
            )
            for h in local_hits
        ]

        online_used = False
        web_hits = []
        if use_online:
            cached = self.cache.get(query)
            if cached is not None:
                web_hits = cached
            else:
                web_hits = self.web.search(query, max_results=3)
                if web_hits:
                    self.cache.set(query, web_hits)
            online_used = bool(web_hits)
            for w in web_hits:
                citations.append(
                    Citation(
                        source_label=w.title,
                        reference=w.url,
                        evidence_type=w.evidence_type,
                    )
                )

        valid, _ = self.validator.validate(citations)
        if not valid:
            return ResearchReport(
                query=query,
                answer=(
                    "I could not find verified local or online sources for this query."
                ),
                citations=[],
                online_used=online_used,
                uncertain=True,
            )

        passages = [h.content for h in local_hits] + [w.snippet for w in web_hits]
        return ResearchReport(
            query=query,
            answer="\n\n".join(passages),
            citations=citations,
            online_used=online_used,
            uncertain=False,
        )
