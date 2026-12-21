"""Data models for Stage 15 feedback, experience, and adaptation proposals."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional


class OutcomeStatus(str, Enum):
    SUCCESSFUL = "successful"
    PARTIALLY_SUCCESSFUL = "partially_successful"
    FAILED = "failed"
    UNVERIFIED = "unverified"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class FeedbackRecord:
    id: Optional[int]
    text: str
    sentiment: str  # "positive" | "negative" | "ambiguous"
    language: str
    project: Optional[str] = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass(frozen=True)
class ExperienceRecord:
    id: Optional[int]
    workflow_id: str
    tool_name: str
    outcome: OutcomeStatus
    project: Optional[str] = None
    error_category: Optional[str] = None
    duration_ms: float = 0.0
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass
class AdaptationProposal:
    proposal_id: str
    setting_key: str
    current_value: str
    proposed_value: str
    reason: str
    evidence_refs: List[str]
    expected_benefit: str
    possible_risks: str
    approved: bool = False
    rolled_back: bool = False
