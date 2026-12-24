"""Lightweight local clap activation detector for PCM16 audio frames."""

from __future__ import annotations

import logging
import math
import struct
import time
from dataclasses import dataclass

logger = logging.getLogger("jarvis.voice.clap")


@dataclass(frozen=True)
class ClapResult:
    """Result of analyzing a single PCM16 frame for an intentional clap."""

    detected: bool
    peak_energy: float
    crest_factor: float
    reason: str  # "clap" | "disabled" | "tts_suppressed" | "debounce" | "below_peak" | "low_crest" | "awaiting_second" | "empty"


class ClapDetector:
    """Impulsive clap detector using peak amplitude + crest factor (peak / RMS)."""

    def __init__(
        self,
        enabled: bool = True,
        sensitivity: float = 0.7,
        debounce_seconds: float = 1.2,
        required_claps: int = 1,
        double_clap_window_s: float = 0.8,
        min_crest_factor: float = 3.5,
    ) -> None:
        self._enabled = bool(enabled)
        self._sensitivity = max(0.0, min(1.0, float(sensitivity)))
        self._debounce_seconds = max(0.0, float(debounce_seconds))
        self._required_claps = 2 if int(required_claps) >= 2 else 1
        self._double_clap_window_s = max(0.2, float(double_clap_window_s))
        self._min_crest_factor = max(2.0, float(min_crest_factor))
        self._tts_active = False
        self._last_trigger_ts = 0.0
        self._last_impulse_ts = 0.0
        self._clap_count = 0
        self._noise_peak = 300.0
        self._noise_rms = 80.0
        self.last_result: ClapResult | None = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = bool(value)

    @property
    def sensitivity(self) -> float:
        return self._sensitivity

    def set_sensitivity(self, value: float) -> None:
        self._sensitivity = max(0.0, min(1.0, float(value)))

    def set_tts_active(self, active: bool) -> None:
        self._tts_active = bool(active)

    def _peak_threshold(self) -> float:
        # Adaptive floor scaled by sensitivity:
        # Base sensitivity 1.0 -> 3200, 0.7 -> 4400, 0.0 -> 7200
        # Always stays well above tracked room ambient peak noise.
        base = 7200.0 - (self._sensitivity * 4000.0)
        return max(base, self._noise_peak * 4.0)

    def reset(self) -> None:
        self._last_impulse_ts = 0.0
        self._clap_count = 0

    def process_frame(self, pcm16_bytes: bytes) -> ClapResult:
        if not self._enabled:
            res = ClapResult(False, 0.0, 0.0, "disabled")
            self.last_result = res
            return res
        if self._tts_active:
            res = ClapResult(False, 0.0, 0.0, "tts_suppressed")
            self.last_result = res
            return res
        now = time.monotonic()
        if (now - self._last_trigger_ts) < self._debounce_seconds:
            res = ClapResult(False, 0.0, 0.0, "debounce")
            self.last_result = res
            return res
        if len(pcm16_bytes) < 2:
            res = ClapResult(False, 0.0, 0.0, "empty")
            self.last_result = res
            return res

        count = len(pcm16_bytes) // 2
        samples = struct.unpack(f"<{count}h", pcm16_bytes[: count * 2])
        peak = float(max(abs(s) for s in samples))
        rms = math.sqrt(sum(s * s for s in samples) / count)
        crest = (peak / rms) if rms > 0 else 0.0
        threshold = self._peak_threshold()

        if peak < threshold:
            # Smoothly track quiet room noise floor without letting loud spikes skew it
            self._noise_peak = 0.92 * self._noise_peak + 0.08 * min(peak, 1500.0)
            self._noise_rms = 0.92 * self._noise_rms + 0.08 * min(rms, 600.0)
            res = ClapResult(False, round(peak, 2), round(crest, 2), "below_peak")
            self.last_result = res
            return res
        if crest < self._min_crest_factor:
            res = ClapResult(False, round(peak, 2), round(crest, 2), "low_crest")
            self.last_result = res
            logger.debug("Clap rejected (low_crest): peak=%.0f rms=%.0f crest=%.2f", peak, rms, crest)
            return res

        if self._required_claps == 1:
            self._last_trigger_ts = now
            self.reset()
            res = ClapResult(True, round(peak, 2), round(crest, 2), "clap")
            self.last_result = res
            logger.debug("Clap detected: peak=%.0f thresh=%.0f crest=%.2f", peak, threshold, crest)
            return res

        if self._clap_count == 0 or (now - self._last_impulse_ts) > self._double_clap_window_s:
            self._clap_count = 1
            self._last_impulse_ts = now
            res = ClapResult(False, round(peak, 2), round(crest, 2), "awaiting_second")
            self.last_result = res
            return res

        self._last_trigger_ts = now
        self.reset()
        res = ClapResult(True, round(peak, 2), round(crest, 2), "clap")
        self.last_result = res
        return res
