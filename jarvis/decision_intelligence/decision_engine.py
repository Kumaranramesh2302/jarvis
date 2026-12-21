"""Multi-criteria decision analysis, confidence management, and reasoning (Stage 26)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class DecisionOption:
    name: str
    scores: Dict[str, float]  # criterion -> 0..10
    risks: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DecisionAnalysis:
    recommended_option: Optional[str]
    ranked_scores: Dict[str, float]
    confidence: str  # "high" | "medium" | "low"
    uncertain: bool
    explanation: str


class DecisionSupportEngine:
    """Evaluates alternatives using user-defined criteria weights without making silent consequential choices."""

    def analyze(
        self,
        options: List[DecisionOption],
        weights: Dict[str, float],
    ) -> DecisionAnalysis:
        if not options or not weights:
            return DecisionAnalysis(
                recommended_option=None,
                ranked_scores={},
                confidence="low",
                uncertain=True,
                explanation="Insufficient options or criteria weights to make a recommendation.",
            )

        ranked: Dict[str, float] = {}
        for opt in options:
            total = sum(opt.scores.get(c, 0.0) * w for c, w in weights.items())
            ranked[opt.name] = round(total, 2)

        sorted_opts = sorted(ranked.items(), key=lambda x: x[1], reverse=True)
        best_name, best_score = sorted_opts[0]
        gap = best_score - sorted_opts[1][1] if len(sorted_opts) > 1 else best_score
        confidence = "high" if gap >= 2.0 else ("medium" if gap >= 0.5 else "low")
        return DecisionAnalysis(
            recommended_option=best_name,
            ranked_scores=ranked,
            confidence=confidence,
            uncertain=(confidence == "low"),
            explanation=f"Top option '{best_name}' scored {best_score} based on weighted criteria.",
        )
