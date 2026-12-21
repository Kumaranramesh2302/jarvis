"""Text-to-Speech (TTS) with Windows SAPI support, speed/volume, and text-only fallback."""

from __future__ import annotations

import asyncio
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class TTSConfig:
    """Configuration for speech synthesis."""

    rate: int = 1  # -10 to 10 for Windows SAPI (1 = natural slightly brisk)
    volume: int = 90  # 0 to 100
    text_only: bool = False


class BaseTTS(ABC):
    """Abstract Text-to-Speech interface."""

    def __init__(self, config: Optional[TTSConfig] = None) -> None:
        self.config = config or TTSConfig()
        self._speaking = False

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    @property
    @abstractmethod
    def name(self) -> str:
        """TTS backend identifier."""

    @abstractmethod
    async def speak(self, text: str, language: str = "english") -> None:
        """Speak the given text in the appropriate voice."""

    @abstractmethod
    async def stop(self) -> None:
        """Immediately stop speaking (for barge-in interruption)."""


class TextOnlyTTS(BaseTTS):
    """Fallback TTS that outputs no audio (for headless/muted/non-audio mode)."""

    @property
    def name(self) -> str:
        return "text_only"

    async def speak(self, text: str, language: str = "english") -> None:
        if not text.strip():
            return
        self._speaking = True
        try:
            await asyncio.sleep(0)
        finally:
            self._speaking = False

    async def stop(self) -> None:
        self._speaking = False


class WindowsSAPITTS(BaseTTS):
    """Offline Windows TTS using built-in System.Speech.Synthesis."""

    def __init__(self, config: Optional[TTSConfig] = None) -> None:
        super().__init__(config)
        self._proc: Optional[asyncio.subprocess.Process] = None

    @property
    def name(self) -> str:
        return "windows_sapi"

    async def speak(self, text: str, language: str = "english") -> None:
        cleaned = (text or "").strip()
        if not cleaned or self.config.text_only:
            return

        # Escape single quotes for PowerShell literal
        safe_text = cleaned.replace("'", "''")
        rate = max(-10, min(10, int(self.config.rate)))
        volume = max(0, min(100, int(self.config.volume)))

        # Select Tamil voice if available when language == 'tamil'
        voice_hint = (
            "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'ta-*' } | Select-Object -First 1; "
            "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
            if language == "tamil"
            else ""
        )
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {rate}; $s.Volume = {volume}; "
            f"{voice_hint}"
            f"$s.Speak('{safe_text}')"
        )

        self._speaking = True
        try:
            self._proc = await asyncio.create_subprocess_exec(
                "powershell",
                "-NoProfile",
                "-Command",
                ps_script,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await self._proc.wait()
        finally:
            self._proc = None
            self._speaking = False

    async def stop(self) -> None:
        if self._proc is not None and self._proc.returncode is None:
            try:
                self._proc.terminate()
                await asyncio.wait_for(self._proc.wait(), timeout=1.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        self._speaking = False


def build_tts(config: Optional[TTSConfig] = None) -> BaseTTS:
    """Create the best available TTS backend."""
    cfg = config or TTSConfig()
    if cfg.text_only or sys.platform != "win32":
        return TextOnlyTTS(cfg)
    return WindowsSAPITTS(cfg)
