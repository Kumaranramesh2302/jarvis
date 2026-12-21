"""Microphone audio capture with privacy mute/kill-switch and mock support."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Deque, Iterable, Optional


class AudioInputError(RuntimeError):
    """Raised when audio input cannot be initialized or read."""


@dataclass(frozen=True)
class AudioConfig:
    """Configuration for PCM16 mono audio capture."""

    sample_rate: int = 16000
    channels: int = 1
    frame_duration_ms: int = 30
    save_audio: bool = False  # Privacy default: never save audio permanently

    @property
    def frame_samples(self) -> int:
        return int(self.sample_rate * self.frame_duration_ms / 1000)


@dataclass(frozen=True)
class AudioFrame:
    """A single PCM16 audio frame."""

    data: bytes
    sample_rate: int
    channels: int


class BaseAudioInput(ABC):
    """Abstract interface for microphone or simulated audio input."""

    def __init__(self, config: Optional[AudioConfig] = None) -> None:
        self.config = config or AudioConfig()
        self._muted: bool = False
        self._active: bool = False

    @property
    def is_muted(self) -> bool:
        return self._muted

    @property
    def is_active(self) -> bool:
        return self._active

    def mute(self) -> None:
        """Engage microphone mute / privacy kill-switch."""
        self._muted = True

    def unmute(self) -> None:
        """Disengage microphone mute."""
        self._muted = False

    @abstractmethod
    async def start(self) -> None:
        """Start audio capture stream."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop audio capture stream."""

    @abstractmethod
    async def read_frame(self) -> Optional[AudioFrame]:
        """Read one audio frame, or None if muted/stopped."""


class MicrophoneAudioInput(BaseAudioInput):
    """Real-time microphone capture using optional `sounddevice`."""

    def __init__(self, config: Optional[AudioConfig] = None) -> None:
        super().__init__(config)
        self._stream = None
        self._queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=64)

    async def start(self) -> None:
        try:
            import sounddevice as sd  # type: ignore[import-not-found]
        except ImportError as exc:
            raise AudioInputError(
                "Microphone capture requires 'sounddevice' (not installed). "
                "Install it or use text/mock fallback."
            ) from exc

        loop = asyncio.get_running_loop()

        def _callback(indata, frames, time_info, status) -> None:  # type: ignore[no-untyped-def]
            if self._muted or not self._active or loop.is_closed():
                return
            pcm_bytes = bytes(indata)
            try:
                loop.call_soon_threadsafe(self._enqueue_nowait, pcm_bytes)
            except RuntimeError:
                return

        try:
            self._stream = sd.RawInputStream(
                samplerate=self.config.sample_rate,
                blocksize=self.config.frame_samples,
                channels=self.config.channels,
                dtype="int16",
                callback=_callback,
            )
            self._active = True
            self._stream.start()
        except Exception as exc:
            self._active = False
            raise AudioInputError(f"Failed to open microphone: {exc}") from exc

    def _enqueue_nowait(self, pcm_bytes: bytes) -> None:
        if self._queue.full():
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            self._queue.put_nowait(pcm_bytes)
        except asyncio.QueueFull:
            pass

    async def stop(self) -> None:
        self._active = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None

    async def read_frame(self) -> Optional[AudioFrame]:
        if not self._active or self._muted:
            return None
        try:
            data = await asyncio.wait_for(self._queue.get(), timeout=0.5)
        except asyncio.TimeoutError:
            return None
        return AudioFrame(
            data=data,
            sample_rate=self.config.sample_rate,
            channels=self.config.channels,
        )


class MockAudioInput(BaseAudioInput):
    """Deterministic in-memory audio input for automated testing."""

    def __init__(
        self,
        frames: Optional[Iterable[bytes]] = None,
        config: Optional[AudioConfig] = None,
    ) -> None:
        super().__init__(config)
        self._frames: Deque[bytes] = deque(frames or [])

    def push_frame(self, data: bytes) -> None:
        self._frames.append(data)

    async def start(self) -> None:
        self._active = True

    async def stop(self) -> None:
        self._active = False

    async def read_frame(self) -> Optional[AudioFrame]:
        if not self._active or self._muted or not self._frames:
            return None
        return AudioFrame(
            data=self._frames.popleft(),
            sample_rate=self.config.sample_rate,
            channels=self.config.channels,
        )
