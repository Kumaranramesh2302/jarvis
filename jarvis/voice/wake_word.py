"""Local wake-word detection for 'Hey Jarvis'."""

from __future__ import annotations

import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class WakeWordResult:
    """Result of a wake-word check."""

    detected: bool
    phrase: str
    confidence: float
    source: str  # "acoustic" | "transcript" | "muted" | "cooldown"


class BaseWakeWordDetector(ABC):
    """Abstract local wake-word detector."""

    @abstractmethod
    def detect_audio(self, pcm16_bytes: bytes) -> WakeWordResult:
        """Analyze raw PCM16 audio locally for the wake phrase."""

    @abstractmethod
    def detect_text(self, transcript: str) -> WakeWordResult:
        """Analyze a local transcript for the wake phrase."""


class LocalWakeWordDetector(BaseWakeWordDetector):
    """Local-only wake-word detector for 'Hey Jarvis', 'Hi Jarvis', and 'Jarvis'."""

    _WAKE_PATTERN = re.compile(
        r"\b(?:(?:hey|hi|hello|ok|okay)[\s,]+)?(?:jarvis|jarves|jharvis|jarvish)\b",
        re.IGNORECASE,
    )
    _STRICT_PATTERN = re.compile(r"\b(?:hey|hi)[\s,]+jarvis\b", re.IGNORECASE)

    def __init__(
        self,
        cooldown_seconds: float = 2.0,
        sensitivity: float = 0.7,
    ) -> None:
        self._cooldown_seconds = max(0.0, float(cooldown_seconds))
        self._sensitivity = max(0.0, min(1.0, float(sensitivity)))
        self._last_trigger_ts: float = 0.0
        self._muted: bool = False
        self._tts_active: bool = False
        self._oww_model = self._try_load_openwakeword()

    @staticmethod
    def _try_load_openwakeword() -> object | None:
        try:
            import openwakeword  # type: ignore[import-not-found]  # noqa: F401
            return True
        except ImportError:
            return None

    @property
    def is_acoustic_model_available(self) -> bool:
        """True if an acoustic wake-word model (e.g. openwakeword) is installed."""
        return self._oww_model is not None

    @property
    def is_muted(self) -> bool:
        return self._muted

    @property
    def sensitivity(self) -> float:
        return self._sensitivity

    def set_sensitivity(self, value: float) -> None:
        self._sensitivity = max(0.0, min(1.0, float(value)))

    def set_tts_active(self, active: bool) -> None:
        """Suppress self-triggering while JARVIS TTS playback is active."""
        self._tts_active = bool(active)

    def mute(self) -> None:
        self._muted = True

    def unmute(self) -> None:
        self._muted = False

    def _in_cooldown(self) -> bool:
        return (time.monotonic() - self._last_trigger_ts) < self._cooldown_seconds

    def detect_audio(self, pcm16_bytes: bytes) -> WakeWordResult:
        if self._muted or self._tts_active:
            return WakeWordResult(False, "hey jarvis", 0.0, "muted")
        if self._in_cooldown():
            return WakeWordResult(False, "hey jarvis", 0.0, "cooldown")
        if not self.is_acoustic_model_available or not pcm16_bytes:
            return WakeWordResult(False, "hey jarvis", 0.0, "acoustic")
        # Acoustic model hook when openwakeword is installed
        return WakeWordResult(False, "hey jarvis", 0.0, "acoustic")

    def detect_text(self, transcript: str) -> WakeWordResult:
        if self._muted or self._tts_active:
            return WakeWordResult(False, "hey jarvis", 0.0, "muted")
        if self._in_cooldown():
            return WakeWordResult(False, "hey jarvis", 0.0, "cooldown")
        text = (transcript or "").strip()
        pattern = self._WAKE_PATTERN if self._sensitivity >= 0.4 else self._STRICT_PATTERN
        match = pattern.search(text)
        if match:
            self._last_trigger_ts = time.monotonic()
            confidence = 0.95 if "hey" in match.group(0).lower() or "hi" in match.group(0).lower() else 0.85
            return WakeWordResult(True, match.group(0).lower(), confidence, "transcript")
        return WakeWordResult(False, "hey jarvis", 0.0, "transcript")
