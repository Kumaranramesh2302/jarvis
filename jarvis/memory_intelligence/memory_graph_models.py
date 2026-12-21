"""Models for Stage 21 Personal Knowledge Graph & Temporal Memory."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass(frozen=True)
class EntityNode:
    entity_id: str
    entity_type: str  # project | goal | task | decision | document | preference
    label: str
    project: Optional[str] = None
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass(frozen=True)
class RelationshipEdge:
    source_id: str
    relation: str
    target_id: str
    explicit: bool = True
    project: Optional[str] = None


@dataclass(frozen=True)
class TemporalFact:
    fact_id: str
    subject_id: str
    attribute: str
    value: str
    is_current: bool = True
    project: Optional[str] = None
    recorded_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
