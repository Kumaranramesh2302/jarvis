"""Pattern analyzer with minimum evidence thresholds."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import List

from jarvis.adaptive.feedback_models import ExperienceRecord, OutcomeStatus


@dataclass(frozen=True)
class RecurringPattern:
    tool_name: str
    outcome: OutcomeStatus
    occurrences: int
    evidence_ids: List[str]


class PatternAnalyzer:
    """Identifies recurring workflow patterns only when minimum evidence is met."""

    def __init__(self, min_evidence: int = 2) -> None:
        self._min_evidence = min_evidence

    def find_patterns(self, records: List[ExperienceRecord]) -> List[RecurringPattern]:
        counts: Counter[tuple[str, OutcomeStatus]] = Counter()
        refs: dict[tuple[str, OutcomeStatus], List[str]] = {}

        for r in records:
            key = (r.tool_name, r.outcome)
            counts[key] += 1
            refs.setdefault(key, []).append(r.workflow_id)

        patterns: List[RecurringPattern] = []
        for (tool, outcome), count in counts.items():
            if count >= self._min_evidence:
                patterns.append(
                    RecurringPattern(
                        tool_name=tool,
                        outcome=outcome,
                        occurrences=count,
                        evidence_ids=refs[(tool, outcome)],
                    )
                )
        return patterns
