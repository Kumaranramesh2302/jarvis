"""Stage 42: ModelRouter, ProviderHealth, and UsageTracker."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from jarvis.intelligence.provider import BaseProvider


@dataclass
class ProviderHealth:
    name: str
    healthy: bool = True
    consecutive_failures: int = 0


class UsageTracker:
    def __init__(self) -> None:
        self.requests_by_provider: Dict[str, int] = {}

    def record(self, provider_name: str) -> None:
        self.requests_by_provider[provider_name] = (
            self.requests_by_provider.get(provider_name, 0) + 1
        )


class ModelRouter:
    """Routes inference requests across registered providers with circuit-breaker health."""

    def __init__(self, failure_threshold: int = 3) -> None:
        self._providers: Dict[str, BaseProvider] = {}
        self._health: Dict[str, ProviderHealth] = {}
        self._threshold = failure_threshold
        self.usage = UsageTracker()

    def register(self, provider: BaseProvider) -> None:
        self._providers[provider.name] = provider
        self._health[provider.name] = ProviderHealth(provider.name)

    def mark_failure(self, name: str) -> None:
        h = self._health.get(name)
        if h:
            h.consecutive_failures += 1
            if h.consecutive_failures >= self._threshold:
                h.healthy = False

    def select(self, preferred: str = "local", offline: bool = False) -> BaseProvider:
        order = [preferred, "local", "mock"] if offline else [preferred, "local", "cloud", "mock"]
        for name in order:
            if offline and name == "cloud":
                continue
            prov = self._providers.get(name)
            h = self._health.get(name)
            if prov is not None and h is not None and h.healthy:
                self.usage.record(name)
                return prov
        raise RuntimeError("No healthy AI provider available.")
