"""Evidence-based recommendation engine with deduplication and opt-out."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Set

from jarvis.adaptive.feedback_models import OutcomeStatus
from jarvis.adaptive.pattern_analyzer import RecurringPattern


@dataclass(frozen=True)
class Recommendation:
    id: str
    message: str
    reason: str
    evidence_ids: List[str]


class RecommendationEngine:
    """Generates traceable, deduplicated recommendations from recurring patterns."""

    def __init__(self, enabled: bool = True) -> None:
        self._enabled = enabled
        self._dismissed: Set[str] = set()

    def pause(self) -> None:
        self._enabled = False

    def resume(self) -> None:
        self._enabled = True

    def dismiss(self, rec_id: str) -> None:
        self._dismissed.add(rec_id)

    def generate(self, patterns: List[RecurringPattern]) -> List[Recommendation]:
        if not self._enabled:
            return []
        recs: List[Recommendation] = []
        for p in patterns:
            if p.outcome == OutcomeStatus.FAILED:
                rid = f"rec:fail:{p.tool_name}"
                if rid in self._dismissed:
                    continue
                recs.append(
                    Recommendation(
                        id=rid,
                        message=f"Tool '{p.tool_name}' failed {p.occurrences} times. Add a pre-check?",
                        reason=f"Observed {p.occurrences} failures for '{p.tool_name}'.",
                        evidence_ids=p.evidence_ids,
                    )
                )
        return recs
