"""Stage 45: Production Metrics & Observability Collector."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class MetricsCollector:
    """Collects request, latency, and error metrics without storing secrets."""

    request_count: int = 0
    error_count: int = 0
    total_latency_ms: float = 0.0
    by_endpoint: Dict[str, int] = field(default_factory=dict)

    def record_request(self, endpoint: str, latency_ms: float, error: bool = False) -> None:
        self.request_count += 1
        self.total_latency_ms += latency_ms
        if error:
            self.error_count += 1
        self.by_endpoint[endpoint] = self.by_endpoint.get(endpoint, 0) + 1

    @property
    def avg_latency_ms(self) -> float:
        return round(self.total_latency_ms / self.request_count, 2) if self.request_count else 0.0
