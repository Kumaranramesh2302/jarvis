"""Stage 54: Latency percentile & throughput profiler."""

from __future__ import annotations

from typing import Dict, List


def compute_percentiles(samples_ms: List[float]) -> Dict[str, float]:
    if not samples_ms:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
    ordered = sorted(samples_ms)
    n = len(ordered)
    return {
        "p50": ordered[int(0.50 * (n - 1))],
        "p95": ordered[int(0.95 * (n - 1))],
        "p99": ordered[int(0.99 * (n - 1))],
    }
