"""Turn detection, interruption, pronunciation, and voice session state (Stage 22)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class InterruptionDecision:
    stop_speech: bool
    cancel_workflow: bool
    reason: str


class TurnDetector:
    """Detects natural conversational turn endpoints."""

    def is_turn_complete(self, partial_text: str, silence_ms: int) -> bool:
        cleaned = (partial_text or "").strip()
        if not cleaned:
            return False
        if cleaned.endswith((".", "?", "!")):
            return True
        return silence_ms >= 700


class InterruptionManager:
    """Distinguishes stopping speech from cancelling an executing workflow."""

    _STOP_SPEECH_RE = re.compile(r"\b(?:wait|stop|simple-ah|hold\s+on|niruthu)\b", re.IGNORECASE)
    _CANCEL_WF_RE = re.compile(r"\b(?:cancel\s+workflow|abort\s+task)\b", re.IGNORECASE)

    def evaluate(self, utterance: str) -> InterruptionDecision:
        if self._CANCEL_WF_RE.search(utterance or ""):
            return InterruptionDecision(True, True, "Explicit workflow cancellation requested.")
        if self._STOP_SPEECH_RE.search(utterance or ""):
            return InterruptionDecision(True, False, "Speech interruption requested.")
        return InterruptionDecision(False, False, "Normal utterance.")


class PronunciationManager:
    """Normalizes technical abbreviations for clearer TTS output."""

    _REPLACEMENTS: Dict[str, str] = {
        "API": "A P I",
        "SQL": "S Q L",
        "JSON": "Jason",
        "CLI": "C L I",
    }

    def prepare_for_speech(self, text: str) -> str:
        out = text
        for k, v in self._REPLACEMENTS.items():
            out = re.sub(rf"\b{k}\b", v, out)
        return out
