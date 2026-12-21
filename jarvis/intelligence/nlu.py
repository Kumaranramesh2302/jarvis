"""Multilingual Natural Language Understanding (Tamil, English, Tanglish)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class IntentType(str, Enum):
    QUESTION = "question"
    COMMAND = "command"
    PLANNING = "planning"
    COMPARISON = "comparison"
    CORRECTION = "correction"
    CONFIRMATION = "confirmation"
    CLARIFICATION_NEEDED = "clarification_needed"
    CONVERSATION = "conversation"


_PREVIOUS_REF_RE = re.compile(
    r"(?:"
    r"\bthat\s+project\b|\bprevious\s+task\b|\byesterday'?s\s+work\b|"
    r"\bearlier\s+decision\b|\bantha\s+project\b|\bmunnadi\s+sonna\b|"
    r"அந்த\s+திட்டம்|முந்தைய\s+வேலை"
    r")",
    re.IGNORECASE,
)

_DESTRUCTIVE_RE = re.compile(
    r"\b(?:delete\s+all|wipe|format|drop\s+table|rm\s+-rf|shutdown|destroy)\b",
    re.IGNORECASE,
)

_COMPARISON_RE = re.compile(
    r"\b(?:compare|vs|versus|difference\s+between|better\s+than|ethu\s+best)\b",
    re.IGNORECASE,
)

_PLANNING_RE = re.compile(
    r"(?:\b(?:plan|steps|break\s+down|roadmap|step\s+by\s+step|first\s+.+\s+then)\b|"
    r"\b(?:epdi\s+pannalam|step\s+sollu)\b)",
    re.IGNORECASE,
)

_CORRECTION_RE = re.compile(
    r"^(?:no,?\s+|actually,?\s+|illa,?\s+|sorry,?\s+i\s+meant\b)",
    re.IGNORECASE,
)

_CONFIRMATION_RE = re.compile(
    r"^(?:yes|yeah|yep|ok|okay|sure|proceed|confirm|aama|seri|sari|ஆம்|சரி)[.!]?$",
    re.IGNORECASE,
)

_QUESTION_RE = re.compile(
    r"(?:\?$|\b(?:what|why|how|when|where|who|which|explain|enna|epdi|eppo|yaar)\b|"
    r"என்ன|எப்படி|ஏன்)",
    re.IGNORECASE,
)

_PROJECT_RE = re.compile(r"\b([A-Za-z0-9_-]+)\s+project\b", re.IGNORECASE)


@dataclass(frozen=True)
class NLUResult:
    """Structured NLU output for a user utterance."""

    intent: IntentType
    entities: Dict[str, List[str]] = field(default_factory=dict)
    references_previous: bool = False
    is_ambiguous: bool = False
    clarification_question: Optional[str] = None
    requires_authorization: bool = False


class NaturalLanguageUnderstanding:
    """Analyzes Tamil, English, and Tanglish utterances for intent, entities, and safety."""

    def analyze(self, text: str, language: str = "english") -> NLUResult:
        cleaned = (text or "").strip()
        if not cleaned:
            return NLUResult(
                intent=IntentType.CLARIFICATION_NEEDED,
                is_ambiguous=True,
                clarification_question="Please provide a request or question.",
            )

        projects: List[str] = []
        proj_match = _PROJECT_RE.search(cleaned)
        if proj_match:
            cand = proj_match.group(1)
            if cand.lower() not in ("my", "the", "this", "that", "a", "intha", "antha"):
                projects.append(cand)

        references_previous = bool(_PREVIOUS_REF_RE.search(cleaned))
        requires_auth = bool(_DESTRUCTIVE_RE.search(cleaned))

        # Ambiguity check: very short underspecified commands like "do it" / "fix that"
        if cleaned.lower() in ("do it", "fix it", "fix that", "run it", "itha pannu", "அதை செய்"):
            return NLUResult(
                intent=IntentType.CLARIFICATION_NEEDED,
                entities={"projects": projects},
                references_previous=True,
                is_ambiguous=True,
                clarification_question=self._clarification_for(language),
                requires_authorization=requires_auth,
            )

        if _CONFIRMATION_RE.match(cleaned):
            intent = IntentType.CONFIRMATION
        elif _CORRECTION_RE.search(cleaned):
            intent = IntentType.CORRECTION
        elif _COMPARISON_RE.search(cleaned):
            intent = IntentType.COMPARISON
        elif _PLANNING_RE.search(cleaned):
            intent = IntentType.PLANNING
        elif _QUESTION_RE.search(cleaned):
            intent = IntentType.QUESTION
        else:
            intent = IntentType.COMMAND

        return NLUResult(
            intent=intent,
            entities={"projects": projects},
            references_previous=references_previous,
            is_ambiguous=False,
            requires_authorization=requires_auth,
        )

    @staticmethod
    def _clarification_for(language: str) -> str:
        if language == "tamil":
            return "நீங்கள் எந்த செயலைச் செய்ய வேண்டும் என்பதைத் தெளிவாகக் கூற முடியுமா?"
        if language == "tanglish":
            return "Neenga exact-aa enna pannanum nu konjam clear-aa solla mudiyuma?"
        return "Could you clarify which specific action or task you would like me to perform?"
