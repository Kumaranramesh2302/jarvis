"""Data models for Stage 13 Multimodal attachments and analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class MediaAttachment:
    path: str
    media_type: str  # "image" | "document"
    mime_type: str
    size_bytes: int
    width: Optional[int] = None
    height: Optional[int] = None


@dataclass(frozen=True)
class OCRResult:
    text: str
    engine: str
    confidence: float = 0.0


@dataclass(frozen=True)
class VisionAnalysis:
    summary: str
    extracted_text: str
    provider: str
    uncertain: bool = False
    warnings: List[str] = field(default_factory=list)
