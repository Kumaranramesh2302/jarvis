"""Reproducible evaluation & regression tracker (Stage 38)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class BenchmarkRecord:
    version: str
    suite: str
    passed: int
    total: int

    @property
    def pass_rate(self) -> float:
        return round((self.passed / self.total) * 100.0, 2) if self.total else 0.0


class RegressionTracker:
    def __init__(self) -> None:
        self._history: List[BenchmarkRecord] = []

    def record(self, rec: BenchmarkRecord) -> None:
        self._history.append(rec)

    def has_regression(self, current: BenchmarkRecord) -> bool:
        for prev in reversed(self._history):
            if prev.suite == current.suite:
                return current.pass_rate < prev.pass_rate
        return False
