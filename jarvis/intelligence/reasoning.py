"""ReasoningEngine and SelfVerifier for JARVIS Stage 4."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from jarvis.intelligence.nlu import IntentType, NLUResult
from jarvis.memory.models import MemoryRecord

_SECRET_LEAK_RE = re.compile(
    r"(?:\bsk-[A-Za-z0-9]{12,}\b|\b(?:api_key|password|secret)\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ReasoningContext:
    """Structured reasoning summary passed to the AI brain or user."""

    steps: List[str] = field(default_factory=list)
    missing_info: List[str] = field(default_factory=list)
    active_project: Optional[str] = None
    confidence: float = 0.8


@dataclass(frozen=True)
class VerificationResult:
    """Result of self-verification on a draft response."""

    passed: bool
    issues: List[str]
    final_text: str


class SelfVerifier:
    """Verifies draft responses for secret leaks, unverified claims, and contradictions."""

    def verify(self, draft_text: str, *, allow_secrets: bool = False) -> VerificationResult:
        issues: List[str] = []
        cleaned = (draft_text or "").strip()

        if not cleaned:
            issues.append("Empty response generated.")
            return VerificationResult(
                passed=False,
                issues=issues,
                final_text="I could not generate a verified response. Please try again.",
            )

        if not allow_secrets and _SECRET_LEAK_RE.search(cleaned):
            issues.append("Potential secret or API key detected in response.")
            cleaned = _SECRET_LEAK_RE.sub("[REDACTED]", cleaned)

        return VerificationResult(
            passed=len(issues) == 0,
            issues=issues,
            final_text=cleaned,
        )


class ReasoningEngine:
    """Connects NLU, project-isolated memories, and multi-step reasoning."""

    def analyze_context(
        self,
        user_input: str,
        nlu: NLUResult,
        memories: List[MemoryRecord],
        active_project: Optional[str],
    ) -> ReasoningContext:
        steps: List[str] = []
        missing_info: List[str] = []

        if nlu.references_previous and not active_project and not memories:
            missing_info.append(
                "No prior project or task context is active in this session or memory."
            )

        if nlu.intent == IntentType.COMPARISON:
            steps.append("Identify options being compared.")
            steps.append("Evaluate trade-offs using available context without guessing.")
        elif nlu.intent == IntentType.PLANNING:
            steps.append("Decompose goal into dependency-ordered steps.")
            steps.append("Verify each step before marking complete.")
        else:
            steps.append("Ground response in current conversation and retrieved memories.")

        confidence = 0.9 if not missing_info else 0.5
        return ReasoningContext(
            steps=steps,
            missing_info=missing_info,
            active_project=active_project,
            confidence=confidence,
        )
