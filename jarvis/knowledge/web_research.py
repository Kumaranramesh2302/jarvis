"""Provider-independent online web research engine."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional
from urllib.parse import urlparse

from jarvis.knowledge.knowledge_errors import ResearchError
from jarvis.knowledge.knowledge_models import SearchResult


class SearchProvider(ABC):
    """Abstract web search provider."""

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """Execute a search query or raise ResearchError."""


class MockSearchProvider(SearchProvider):
    """Deterministic mock search provider for offline testing."""

    def __init__(self, results: Optional[List[SearchResult]] = None, fail: bool = False) -> None:
        self._results = results or []
        self._fail = fail

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        if self._fail:
            raise ResearchError("Simulated network/rate-limit failure.")
        return self._results[:max_results]


class WebResearchEngine:
    """Executes web searches with URL validation, deduplication, and offline guards."""

    def __init__(
        self,
        provider: Optional[SearchProvider] = None,
        online_enabled: bool = False,
    ) -> None:
        self._provider = provider
        self._online_enabled = online_enabled

    @staticmethod
    def is_safe_url(url: str) -> bool:
        parsed = urlparse(url or "")
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        if not self._online_enabled or self._provider is None:
            return []  # Never fabricate results when offline

        raw = self._provider.search(query, max_results=max_results)
        seen_urls: set[str] = set()
        deduped: List[SearchResult] = []
        for item in raw:
            if not self.is_safe_url(item.url) or item.url in seen_urls:
                continue
            seen_urls.add(item.url)
            deduped.append(item)
        return deduped
