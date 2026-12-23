"""Lightweight 2D Holographic Orb, Robot Companion, and real-time audio telemetry.

Pure numpy + tkinter Canvas rendering designed for Windows 10 Intel UHD / low RAM.
"""

from __future__ import annotations

import math
import threading
import time
import tkinter as tk
from dataclasses import dataclass
from typing import Any, Dict

import numpy as np

from jarvis.voice.hands_free import VoiceState

# Red Futuristic Palette (Crimson primary + Cyan/Blue/Violet holographic accents)
PALETTE: Dict[str, str] = {
    "bg": "#080609",
    "bg_sec": "#12090F",
    "glass": "#160c13",
    "border": "#361824",
    "crimson": "#FF1744",
    "ruby": "#B00030",
    "cyan": "#22D3EE",
    "blue": "#3B82F6",
    "violet": "#A855F7",
    "white": "#F8FAFC",
    "silver": "#CBD5E1",
    "muted": "#8A7A84",
    "ok": "#34D399",
    "amber": "#FBBF24",
    "metal_dark": "#15161c",
    "metal_mid": "#232530",
    "metal_hi": "#3f4354",
}


def time_based_greeting(hour: int) -> str:
    if 5 <= hour < 12:
        return "GOOD MORNING"
    if 12 <= hour < 17:
        return "GOOD AFTERNOON"
    return "GOOD EVENING"


def estimate_pitch_hz(samples_int16: np.ndarray, sample_rate: int = 16000) -> float:
    """Fast autocorrelation pitch estimator for human speech range (75-500 Hz)."""
    flat = np.asarray(samples_int16, dtype=np.float32).reshape(-1)
    if flat.size < 256:
        return 0.0
    centered = flat - float(np.mean(flat))
    rms = float(np.sqrt(np.mean(centered * centered)))
    if rms < 180.0:
        return 0.0

    min_lag = max(1, int(sample_rate / 500.0))
    max_lag = min(flat.size // 2, int(sample_rate / 75.0))
    if max_lag <= min_lag:
        return 0.0

    # Windowed autocorrelation using FFT for O(n log n) speed on Intel UHD laptops
    n = 1 << (flat.size * 2 - 1).bit_length()
    spec = np.fft.rfft(centered, n=n)
    ac = np.fft.irfft(spec * np.conj(spec), n=n)[: max_lag + 1]
    if ac[0] <= 0:
        return 0.0

    segment = ac[min_lag : max_lag + 1]
    peak_idx = int(np.argmax(segment))
    peak_val = float(segment[peak_idx])
    if peak_val < 0.25 * float(ac[0]):
        return 0.0
    lag = min_lag + peak_idx
    return round(float(sample_rate) / float(lag), 1)


@dataclass
class AudioTelemetrySnapshot:
    rms: float = 0.0
    peak: float = 0.0
    pitch_hz: float = 0.0
    pitch_norm: float = 0.5  # 0.0 low pitch (75 Hz) .. 1.0 high pitch (400+ Hz)
    source: str = "none"


class AudioTelemetryTracker:
    """Thread-safe smoothed RMS and pitch tracker fed by existing audio streams."""

    def __init__(self, alpha: float = 0.35) -> None:
        self._lock = threading.Lock()
        self._alpha = float(alpha)
        self._rms = 0.0
        self._peak = 0.0
        self._pitch_hz = 0.0
        self._pitch_norm = 0.5
        self._source = "none"
        self._last_update = 0.0

    def update_from_pcm(
        self,
        samples_int16: Any,
        sample_rate: int = 16000,
        source: str = "mic",
    ) -> AudioTelemetrySnapshot:
        arr = np.asarray(samples_int16, dtype=np.float32).reshape(-1)
        if arr.size == 0:
            return self.snapshot()
        peak = float(np.max(np.abs(arr)))
        rms = float(np.sqrt(np.mean(arr * arr)))
        pitch = estimate_pitch_hz(arr, sample_rate=sample_rate)
        rms_norm = min(1.0, rms / 4500.0)
        pitch_norm = max(0.0, min(1.0, (pitch - 85.0) / 290.0)) if pitch > 0 else 0.5

        with self._lock:
            a = self._alpha
            self._rms = (1.0 - a) * self._rms + a * rms_norm
            self._peak = (1.0 - a) * self._peak + a * min(1.0, peak / 20000.0)
            if pitch > 0:
                self._pitch_hz = (1.0 - a) * self._pitch_hz + a * pitch
                self._pitch_norm = (1.0 - a) * self._pitch_norm + a * pitch_norm
            self._source = source
            self._last_update = time.monotonic()
            return AudioTelemetrySnapshot(
                rms=self._rms,
                peak=self._peak,
                pitch_hz=self._pitch_hz,
                pitch_norm=self._pitch_norm,
                source=self._source,
            )

    def snapshot(self) -> AudioTelemetrySnapshot:
        with self._lock:
            age = time.monotonic() - self._last_update if self._last_update else 999.0
            decay = 1.0 if age < 0.25 else max(0.0, 1.0 - (age - 0.25) / 0.6)
            return AudioTelemetrySnapshot(
                rms=self._rms * decay,
                peak=self._peak * decay,
                pitch_hz=self._pitch_hz if decay > 0.1 else 0.0,
                pitch_norm=self._pitch_norm if decay > 0.1 else 0.5,
                source=self._source if decay > 0.05 else "none",
            )


def render_holographic_orb(
    canvas: tk.Canvas,
    cx: float,
    cy: float,
    phase: float,
    state: VoiceState,
    tel: AudioTelemetrySnapshot,
    pal: Dict[str, str] = PALETTE,
) -> None:
    """Render Reference Image 1 inspired holographic orb with pitch/RMS waveforms."""
    # Energy scalar driven by real audio + state
    if state in (VoiceState.SPEECH_DETECTED, VoiceState.SPEAKING):
        energy = max(0.18, tel.rms)
    elif state == VoiceState.LISTENING:
        energy = max(0.08, tel.rms * 0.85)
    elif state == VoiceState.PROCESSING:
        energy = 0.24
    else:
        energy = 0.04

    pitch_shift = (tel.pitch_norm - 0.5) * 2.0  # -1 low .. +1 high
    wave_freq = 2.6 + tel.pitch_norm * 4.4
    breath = math.sin(phase * 0.9) * (4.0 + energy * 10.0)

    # Outer ambient glow rings (crimson rim + cyan/violet holographic core)
    halo_specs = [
        (132 + breath * 0.5, 1, "#2a0c18"),
        (114 + breath * 0.7 + energy * 10, 1, pal["ruby"]),
        (98 + breath * 0.8 + energy * 8, 2, pal["violet"] if state == VoiceState.PROCESSING else pal["blue"]),
        (82 + breath + energy * 6, 2, pal["cyan"]),
    ]
    for r, w, col in halo_specs:
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=col, width=w)

    # Horizontal flowing layered particle waveforms (iconic Reference Image 1 silhouette)
    span = 225
    step = 6
    layer_colors = [pal["cyan"], pal["blue"], pal["violet"], pal["crimson"]]
    for li, lcol in enumerate(layer_colors):
        pts = []
        amp = (12.0 + energy * 52.0) * (1.0 - li * 0.16)
        vertical_bias = -pitch_shift * (6.0 + energy * 14.0) * (1.0 if li % 2 == 0 else -0.6)
        for dx in range(-span, span + 1, step):
            nx = dx / span
            envelope = math.exp(-((abs(nx) * 2.15) ** 2))
            ring_boost = 0.35 + 0.65 * math.exp(-(((abs(nx) - 0.42) * 4.0) ** 2))
            wave = math.sin(dx * 0.045 * (wave_freq / 3.5) + phase * (1.6 + li * 0.35) + li * 1.1)
            y = cy + vertical_bias + wave * amp * envelope * ring_boost
            pts.extend((cx + dx, y))
        if len(pts) >= 4:
            canvas.create_line(*pts, fill=lcol, width=2 if li == 0 else 1, smooth=True)

    # Concentric rotating holographic arcs
    deg = (phase * (52.0 if state == VoiceState.PROCESSING else 36.0)) % 360
    arc_specs = [
        (106 + energy * 8, deg, 68, pal["cyan"], 3),
        (106 + energy * 8, deg + 180, 68, pal["crimson"], 3),
        (90 + energy * 6, -deg * 1.35, 92, pal["violet"], 2),
        (74 + energy * 4, deg * 1.7, 54, pal["blue"], 2),
        (60 + energy * 3, -deg * 2.0, 120, pal["cyan"], 1),
    ]
    for r, start, ext, col, w in arc_specs:
        canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=start, extent=ext, style="arc", outline=col, width=w)

    # Central glowing core
    core_col = (
        pal["crimson"]
        if state == VoiceState.ERROR
        else pal["violet"]
        if state == VoiceState.PROCESSING
        else pal["amber"]
        if state == VoiceState.INTERRUPTED
        else pal["cyan"]
    )
    cr = 46 + breath * 0.6 + energy * 14
    canvas.create_oval(cx - cr, cy - cr, cx + cr, cy + cr, fill="#101a2e", outline=core_col, width=3)
    mr = 26 + energy * 9 + pitch_shift * 3.0
    canvas.create_oval(cx - mr, cy - mr, cx + mr, cy + mr, fill="#1b3b5f", outline=pal["violet"], width=2)
    ir = 12 + energy * 5
    canvas.create_oval(cx - ir, cy - ir, cx + ir, cy + ir, fill=core_col, outline=pal["white"], width=1)

    # Fine orbiting energy particles (bounded count for low CPU)
    pcount = 16
    for i in range(pcount):
        ang = phase * (0.7 + (i % 3) * 0.25) + (2 * math.pi * i / pcount)
        rad = 68 + (i % 4) * 18 + energy * 16 + math.sin(phase * 2 + i) * 4
        px = cx + math.cos(ang) * rad
        py = cy + math.sin(ang) * rad * (0.85 + pitch_shift * 0.12)
        pr = 1.8 if i % 3 == 0 else 1.2
        pcol = pal["cyan"] if i % 3 == 0 else (pal["violet"] if i % 3 == 1 else pal["crimson"])
        canvas.create_oval(px - pr, py - pr, px + pr, py + pr, fill=pcol, outline="")


def render_robot_companion(
    canvas: tk.Canvas,
    cx: float,
    cy: float,
    phase: float,
    state: VoiceState,
    tel: AudioTelemetrySnapshot,
    pal: Dict[str, str] = PALETTE,
) -> None:
    """Render Reference Image 2 inspired cute black metallic robot companion."""
    bob = math.sin(phase * 0.7) * 3.0
    blink = (int(phase * 2.2) % 23 == 0) and state == VoiceState.IDLE
    head_y = cy - 18 + bob
    body_y = cy + 38 + bob * 0.6
    energy = tel.rms if state in (VoiceState.SPEAKING, VoiceState.SPEECH_DETECTED) else 0.0

    # Sleek metallic pedestal
    canvas.create_oval(cx - 56, cy + 72, cx + 56, cy + 96, fill="#0e0c14", outline=pal["ruby"], width=1)
    canvas.create_oval(cx - 42, cy + 68, cx + 42, cy + 84, fill="#191622", outline=pal["violet"], width=1)

    # Subtle holographic data specks around head
    for i, (dx, dy) in enumerate(((-62, -46), (-50, -64), (54, -58), (64, -40), (-68, -24), (66, -18))):
        w = 10 if i % 2 == 0 else 6
        col = pal["cyan"] if (i + int(phase)) % 3 != 0 else pal["crimson"]
        canvas.create_line(cx + dx, head_y + dy, cx + dx + w, head_y + dy, fill=col, width=1)

    # Compact dark metallic torso & thoughtful arms
    canvas.create_oval(cx - 28, body_y - 18, cx + 28, body_y + 34, fill=pal["metal_dark"], outline=pal["metal_hi"], width=1)
    # Crimson rim highlight
    canvas.create_arc(cx - 28, body_y - 18, cx + 28, body_y + 34, start=140, extent=80, style="arc", outline=pal["crimson"], width=2)
    # Arms
    canvas.create_line(cx - 22, body_y - 4, cx - 34, body_y + 18, cx - 16, body_y + 24, fill=pal["metal_mid"], width=9, capstyle="round", joinstyle="round")
    canvas.create_line(cx + 22, body_y - 4, cx + 30, body_y + 12, cx + 8, head_y + 36, fill=pal["metal_mid"], width=9, capstyle="round", joinstyle="round")

    # Iconic violet chest core
    core_r = 8 + energy * 4 + (1.5 if state == VoiceState.PROCESSING else 0.0)
    canvas.create_oval(cx - core_r - 4, body_y + 6 - core_r - 4, cx + core_r + 4, body_y + 6 + core_r + 4, fill="#2e104d", outline=pal["violet"], width=1)
    canvas.create_oval(cx - core_r, body_y + 6 - core_r, cx + core_r, body_y + 6 + core_r, fill=pal["violet"], outline=pal["white"], width=1)

    # Ear discs
    canvas.create_oval(cx - 50, head_y - 12, cx - 36, head_y + 16, fill=pal["metal_dark"], outline=pal["metal_hi"], width=1)
    canvas.create_oval(cx + 36, head_y - 12, cx + 50, head_y + 16, fill=pal["metal_dark"], outline=pal["metal_hi"], width=1)

    # Chibi metallic head
    canvas.create_oval(cx - 44, head_y - 38, cx + 44, head_y + 38, fill=pal["metal_dark"], outline=pal["metal_hi"], width=2)
    # Glossy top highlight & crimson rim light
    canvas.create_arc(cx - 38, head_y - 34, cx + 38, head_y + 26, start=45, extent=90, style="arc", outline="#5a6075", width=2)
    canvas.create_arc(cx - 44, head_y - 38, cx + 44, head_y + 38, start=165, extent=60, style="arc", outline=pal["crimson"], width=2)

    # Subtle eyebrows (tilted slightly for thinking)
    brow_tilt = -3 if state == VoiceState.PROCESSING else 0
    canvas.create_line(cx - 28, head_y - 16 + brow_tilt, cx - 10, head_y - 18, fill="#64748b", width=2, capstyle="round")
    canvas.create_line(cx + 10, head_y - 18, cx + 28, head_y - 16 - brow_tilt, fill="#64748b", width=2, capstyle="round")

    # Expressive cyan glowing eyes
    eye_col = pal["amber"] if state == VoiceState.INTERRUPTED else (pal["violet"] if state == VoiceState.PROCESSING else pal["cyan"])
    for ex in (cx - 17, cx + 17):
        if blink:
            canvas.create_line(ex - 11, head_y + 2, ex + 11, head_y + 2, fill=eye_col, width=3, capstyle="round")
        else:
            ey_h = 14 if state in (VoiceState.LISTENING, VoiceState.SPEAKING, VoiceState.SPEECH_DETECTED) else 11
            canvas.create_oval(ex - 13, head_y - ey_h, ex + 13, head_y + ey_h, fill=eye_col, outline="#0e7490", width=2)
            canvas.create_oval(ex - 6, head_y - 5, ex + 6, head_y + 7, fill="#0b1220", outline="")
            canvas.create_oval(ex - 3, head_y - 6, ex + 2, head_y - 1, fill=pal["white"], outline="")
