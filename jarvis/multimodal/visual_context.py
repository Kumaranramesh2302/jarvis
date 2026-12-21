"""Temporary session-scoped visual/media context separate from long-term memory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from jarvis.multimodal.media_models import MediaAttachment, VisionAnalysis


@dataclass(frozen=True)
class MediaContextItem:
    attachment: MediaAttachment
    analysis: VisionAnalysis


class VisualContextStore:
    """Holds temporary media context for follow-up questions during a session."""

    def __init__(self) -> None:
        self._items: List[MediaContextItem] = []

    def add(self, attachment: MediaAttachment, analysis: VisionAnalysis) -> None:
        self._items.append(MediaContextItem(attachment=attachment, analysis=analysis))

    def latest(self) -> Optional[MediaContextItem]:
        return self._items[-1] if self._items else None

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)
