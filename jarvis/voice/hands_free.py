"""Hands-free continuous voice service with barge-in TTS interruption."""

from __future__ import annotations

import subprocess
import threading
from enum import Enum
from typing import Callable, Optional


class VoiceState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    SPEECH_DETECTED = "SPEECH_DETECTED"
    TRANSCRIBING = "TRANSCRIBING"
    PROCESSING = "PROCESSING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    MUTED = "MUTED"
    ERROR = "ERROR"


class HandsFreeVoiceService:
    """Lightweight Windows SAPI + sounddevice/SpeechRecognition hands-free voice engine."""

    def __init__(self) -> None:
        self.state = VoiceState.IDLE
        self.muted = False
        self._tts_proc: Optional[subprocess.Popen[bytes]] = None
        self._stop_event = threading.Event()
        self._loop_thread: Optional[threading.Thread] = None
        self._recognizer = None

    def speak(self, text: str) -> None:
        self.interrupt()
        self.state = VoiceState.SPEAKING
        safe_text = text.replace('"', "'")
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            f'(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{safe_text}")'
        )
        self._tts_proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._tts_proc.wait()
        self._tts_proc = None
        if self.state == VoiceState.SPEAKING:
            self.state = VoiceState.IDLE

    def interrupt(self) -> None:
        """Immediately stop active TTS playback (barge-in)."""
        if self._tts_proc is not None and self._tts_proc.poll() is None:
            self._tts_proc.terminate()
            self._tts_proc = None
            self.state = VoiceState.INTERRUPTED

    def mute(self) -> None:
        self.muted = True
        self.interrupt()
        self.state = VoiceState.MUTED

    def unmute(self) -> None:
        self.muted = False
        self.state = VoiceState.IDLE

    def listen_and_transcribe(
        self,
        duration_s: float = 5.0,
        sample_rate: int = 16000,
        language: str = "en-IN",
        *,
        silence_timeout_s: float = 0.9,
        max_duration_s: float = 8.0,
        energy_threshold: int = 120,
    ) -> str:
        """Capture real mic audio with silence-based VAD and transcribe via SpeechRecognition."""
        if self.muted:
            raise RuntimeError("Microphone is muted.")
        import numpy as np
        import sounddevice as sd
        import speech_recognition as sr

        chunk_samples = int(0.2 * sample_rate)
        max_chunks = max(1, int(max(duration_s, max_duration_s) / 0.2))
        silence_chunks_limit = max(1, int(silence_timeout_s / 0.2))

        self.state = VoiceState.LISTENING
        chunks = []
        speech_started = False
        silence_chunks = 0

        with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16") as stream:
            for _ in range(max_chunks):
                if self.muted or self._stop_event.is_set():
                    break
                data, _ = stream.read(chunk_samples)
                peak = int(np.abs(data).max()) if len(data) else 0
                if peak >= energy_threshold:
                    speech_started = True
                    silence_chunks = 0
                    self.state = VoiceState.SPEECH_DETECTED
                    chunks.append(data.copy())
                elif speech_started:
                    chunks.append(data.copy())
                    silence_chunks += 1
                    if silence_chunks >= silence_chunks_limit:
                        break

        if not speech_started or not chunks:
            self.state = VoiceState.IDLE
            return ""

        audio_bytes = np.concatenate(chunks, axis=0).tobytes()
        audio = sr.AudioData(audio_bytes, sample_rate, 2)
        self.state = VoiceState.TRANSCRIBING
        if self._recognizer is None:
            self._recognizer = sr.Recognizer()
        rec = self._recognizer
        try:
            text = rec.recognize_google(audio, language=language)
            return text.strip()
        except sr.UnknownValueError:
            return ""
        except Exception as exc:
            self.state = VoiceState.ERROR
            raise RuntimeError(f"Speech recognition failed: {exc}") from exc

    def start_always_on(
        self,
        on_utterance: Callable[[str], None],
        on_state: Optional[Callable[[VoiceState], None]] = None,
    ) -> None:
        """Start continuous hands-free listening loop in a bounded background thread."""
        if self._loop_thread is not None and self._loop_thread.is_alive():
            return
        self._stop_event.clear()

        def _loop() -> None:
            while not self._stop_event.is_set():
                if self.muted:
                    if on_state:
                        on_state(VoiceState.MUTED)
                    self._stop_event.wait(0.25)
                    continue
                try:
                    if on_state:
                        on_state(VoiceState.LISTENING)
                    text = self.listen_and_transcribe(duration_s=5.0)
                    if text and not self._stop_event.is_set():
                        if self.state == VoiceState.SPEAKING:
                            self.interrupt()
                        on_utterance(text)
                except Exception:
                    if on_state:
                        on_state(VoiceState.ERROR)
                    self._stop_event.wait(0.5)

        self._loop_thread = threading.Thread(target=_loop, daemon=True)
        self._loop_thread.start()

    def stop_always_on(self) -> None:
        self._stop_event.set()
        self.interrupt()
        self._loop_thread = None
