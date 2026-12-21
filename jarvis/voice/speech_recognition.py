"""Speech-to-Text (STT) interfaces with local-first and text-fallback support."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


class STTError(RuntimeError):
    """Raised when speech recognition fails."""


@dataclass(frozen=True)
class STTResult:
    """Normalized speech recognition output."""

    text: str
    language: str  # "ta" | "en" | "auto"
    confidence: float
    backend: str


class BaseSpeechRecognizer(ABC):
    """Abstract speech-to-text recognizer."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Backend identifier."""

    @abstractmethod
    async def transcribe(self, pcm16_bytes: bytes, sample_rate: int = 16000) -> STTResult:
        """Transcribe PCM16 mono audio into text."""


class LocalWhisperRecognizer(BaseSpeechRecognizer):
    """Local STT using optional `faster_whisper` (offline, ₹0)."""

    def __init__(self, model_size: str = "base", device: str = "cpu") -> None:
        self._model_size = model_size
        self._device = device
        self._model = None

    @property
    def name(self) -> str:
        return "local_whisper"

    def _ensure_model(self) -> object:
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel  # type: ignore[import-not-found]
        except ImportError as exc:
            raise STTError(
                "LocalWhisperRecognizer requires 'faster-whisper' (not installed)."
            ) from exc
        self._model = WhisperModel(self._model_size, device=self._device)
        return self._model

    async def transcribe(self, pcm16_bytes: bytes, sample_rate: int = 16000) -> STTResult:
        if not pcm16_bytes:
            return STTResult(text="", language="auto", confidence=0.0, backend=self.name)
        model = self._ensure_model()

        def _run() -> STTResult:
            import io
            import wave

            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(pcm16_bytes)
            buf.seek(0)
            segments, info = model.transcribe(buf, beam_size=1)  # type: ignore[attr-defined]
            text = " ".join(seg.text.strip() for seg in segments).strip()
            lang = getattr(info, "language", "auto") or "auto"
            prob = float(getattr(info, "language_probability", 0.0) or 0.0)
            return STTResult(text=text, language=lang, confidence=prob, backend=self.name)

        return await asyncio.to_thread(_run)


class TextFallbackRecognizer(BaseSpeechRecognizer):
    """Graceful offline fallback when no local/cloud STT engine is installed."""

    def __init__(self, canned_text: Optional[str] = None) -> None:
        self._canned_text = canned_text

    @property
    def name(self) -> str:
        return "text_fallback"

    async def transcribe(self, pcm16_bytes: bytes, sample_rate: int = 16000) -> STTResult:
        text = self._canned_text if self._canned_text is not None else ""
        return STTResult(text=text, language="auto", confidence=1.0, backend=self.name)
