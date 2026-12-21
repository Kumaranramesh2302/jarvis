"""Unified Intelligence Hub routing across all JARVIS subsystems (Stage 30)."""

from __future__ import annotations

from dataclasses import dataclass

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.decision_intelligence.decision_engine import DecisionSupportEngine
from jarvis.personalization.personalization_engine import PersonalizationEngine
from jarvis.system_resilience.resilience_engine import ResilienceEngine


@dataclass
class UnifiedIntelligenceHub:
    """Single coherent entry point uniting JARVIS Stages 1–30."""

    brain: JarvisBrain
    decisions: DecisionSupportEngine
    personalization: PersonalizationEngine
    resilience: ResilienceEngine

    @classmethod
    def create_default(cls, config: JarvisConfig | None = None) -> "UnifiedIntelligenceHub":
        cfg = config or JarvisConfig.from_env()
        return cls(
            brain=JarvisBrain(cfg),
            decisions=DecisionSupportEngine(),
            personalization=PersonalizationEngine(),
            resilience=ResilienceEngine(),
        )
