"""Explicit multilingual feedback collector with pause/resume and clarification."""

from __future__ import annotations

import re
from typing import Optional

from jarvis.adaptive.adaptive_errors import FeedbackValidationError
from jarvis.adaptive.feedback_models import FeedbackRecord

_POS_RE = re.compile(r"\b(?:useful|good|great|helpful|nice|nalla|super)\b", re.IGNORECASE)
_NEG_RE = re.compile(
    r"\b(?:complicated|lengthy|wrong|bad|slow|don't\s+suggest|romba\s+lengthy)\b",
    re.IGNORECASE,
)


class FeedbackCollector:
    """Collects explicit Tamil, English, and Tanglish user feedback."""

    def __init__(self, paused: bool = False) -> None:
        self._paused = paused

    @property
    def is_paused(self) -> bool:
        return self._paused

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def collect(
        self,
        text: str,
        language: str = "english",
        project: Optional[str] = None,
    ) -> FeedbackRecord:
        if self._paused:
            raise FeedbackValidationError("Learning is currently paused.")
        cleaned = (text or "").strip()
        if not cleaned:
            raise FeedbackValidationError("Feedback cannot be empty.")

        if _POS_RE.search(cleaned):
            sentiment = "positive"
        elif _NEG_RE.search(cleaned):
            sentiment = "negative"
        else:
            sentiment = "ambiguous"

        return FeedbackRecord(
            id=None,
            text=cleaned,
            sentiment=sentiment,
            language=language,
            project=project,
        )
