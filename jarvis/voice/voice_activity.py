"""Lightweight Voice Activity Detection (VAD) for PCM16 audio."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass


@dataclass(frozen=True)
class VADResult:
    """Result of analyzing a single audio frame."""

    is_speech: bool
    energy_rms: float
    speech_ended: bool


class VoiceActivityDetector:
    """Energy-based VAD with hangover frames to handle natural pauses."""

    def __init__(
        self,
        energy_threshold: float = 350.0,
        hangover_frames: int = 10,
    ) -> None:
        if energy_threshold <= 0:
            raise ValueError("energy_threshold must be positive.")
        if hangover_frames < 1:
            raise ValueError("hangover_frames must be at least 1.")
        self._threshold = energy_threshold
        self._hangover_frames = hangover_frames
        self._in_speech = False
        self._silence_count = 0

    @staticmethod
    def compute_rms(pcm16_bytes: bytes) -> float:
        """Compute Root Mean Square energy of little-endian PCM16 samples."""
        if len(pcm16_bytes) < 2:
            return 0.0
        sample_count = len(pcm16_bytes) // 2
        samples = struct.unpack(f"<{sample_count}h", pcm16_bytes[: sample_count * 2])
        mean_sq = sum(s * s for s in samples) / sample_count
        return math.sqrt(mean_sq)

    def process_frame(self, pcm16_bytes: bytes) -> VADResult:
        """Classify a PCM16 frame as speech or silence."""
        rms = self.compute_rms(pcm16_bytes)
        if rms >= self._threshold:
            self._in_speech = True
            self._silence_count = 0
            return VADResult(is_speech=True, energy_rms=round(rms, 2), speech_ended=False)

        if self._in_speech:
            self._silence_count += 1
            if self._silence_count >= self._hangover_frames:
                self._in_speech = False
                self._silence_count = 0
                return VADResult(
                    is_speech=False, energy_rms=round(rms, 2), speech_ended=True
                )
            return VADResult(is_speech=True, energy_rms=round(rms, 2), speech_ended=False)

        return VADResult(is_speech=False, energy_rms=round(rms, 2), speech_ended=False)

    def reset(self) -> None:
        """Reset internal speech/silence state."""
        self._in_speech = False
        self._silence_count = 0
