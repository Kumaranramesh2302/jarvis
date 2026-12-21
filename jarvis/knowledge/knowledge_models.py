"""Data models for JARVIS Stage 11 Knowledge Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional


@dataclass(frozen=True)
class DocumentChunk:
    doc_id: str
    title: str
    source_path: str
    chunk_index: int
    content: str
    score: float = 0.0


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str
    evidence_type: str = "snippet"  # "snippet" | "full_page"
    retrieved_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass(frozen=True)
class Citation:
    source_label: str
    reference: str  # URL or local file path
    evidence_type: str  # "local_document" | "snippet" | "full_page"
    verified: bool = True


@dataclass(frozen=True)
class ResearchReport:
    query: str
    answer: str
    citations: List[Citation]
    online_used: bool
    uncertain: bool = False
