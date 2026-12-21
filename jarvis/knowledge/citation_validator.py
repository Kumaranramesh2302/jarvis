"""Source verification and citation validation to reduce hallucinations."""

from __future__ import annotations

from typing import List

from jarvis.knowledge.knowledge_models import Citation
from jarvis.knowledge.web_research import WebResearchEngine


class CitationValidator:
    """Validates citations and flags unsupported claims."""

    def validate(self, citations: List[Citation]) -> tuple[bool, List[str]]:
        issues: List[str] = []
        if not citations:
            issues.append("No retrieved sources available to support the claim.")
            return False, issues

        for c in citations:
            if c.evidence_type in ("snippet", "full_page"):
                if not WebResearchEngine.is_safe_url(c.reference):
                    issues.append(f"Invalid or unsafe source URL: '{c.reference}'.")
            elif c.evidence_type == "local_document":
                if not c.reference:
                    issues.append("Missing local document reference.")
            else:
                issues.append(f"Unknown evidence_type: '{c.evidence_type}'.")

        return len(issues) == 0, issues
