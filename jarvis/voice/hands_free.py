"""Hands-free continuous voice service with barge-in TTS interruption."""

from __future__ import annotations

import logging
import subprocess
import threading
import time
from enum import Enum
from typing import Callable, Dict, Optional, Sequence

from jarvis.voice.clap_detector import ClapDetector

logger = logging.getLogger("jarvis.voice.hands_free")


def normalize_language_code(language: str) -> str:
    """Map user-friendly language names to Google STT BCP-47 tags."""
    key = (language or "en-IN").strip().lower()
    mapping = {
        "en": "en-IN",
        "english": "en-IN",
        "en-in": "en-IN",
        "en-us": "en-US",
        "ta": "ta-IN",
        "tamil": "ta-IN",
        "ta-in": "ta-IN",
        "tanglish": "en-IN",
        "auto": "en-IN",
    }
    return mapping.get(key, language or "en-IN")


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
        self.last_error: Optional[str] = None
        self.last_timings: Dict[str, float] = {}
        self.last_barge_in_peak: int = 0
        self._tts_proc: Optional[subprocess.Popen[bytes]] = None
        self._sapi_worker: Optional[subprocess.Popen[str]] = None
        self._sapi_lock = threading.Lock()
        self.clap_detector = ClapDetector(enabled=True, sensitivity=0.7, debounce_seconds=1.2)
        self.telemetry: Optional[object] = None
        try:
            from jarvis.desktop.audio_visualizer import AudioTelemetryTracker
            self.telemetry = AudioTelemetryTracker()
        except Exception:
            self.telemetry = None
        self._stop_event = threading.Event()
        self._loop_thread: Optional[threading.Thread] = None
        self._recognizer = None

    def warm_tts(self) -> bool:
        """Start a single reusable Windows SAPI PowerShell worker to eliminate cold starts."""
        with self._sapi_lock:
            if self._sapi_worker is not None and self._sapi_worker.poll() is None:
                return True
            script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "while (($line = [Console]::In.ReadLine()) -ne $null) { "
                "if ($line -eq '__EXIT__') { break }; "
                "if ($line -eq '__STOP__') { $s.SpeakAsyncCancelAll(); continue }; "
                "$s.Speak($line); "
                "[Console]::Out.WriteLine('__DONE__'); [Console]::Out.Flush() }"
            )
            try:
                self._sapi_worker = subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", script],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    bufsize=1,
                )
                return True
            except Exception as exc:
                self.last_error = f"warm_tts: {type(exc).__name__}: {exc}"
                logger.warning("Failed to start warm SAPI worker: %s", self.last_error)
                self._sapi_worker = None
                return False

    def shutdown_tts(self) -> None:
        """Cleanly terminate the warm SAPI worker on app exit."""
        with self._sapi_lock:
            proc = self._sapi_worker
            self._sapi_worker = None
        if proc is not None and proc.poll() is None:
            try:
                if proc.stdin:
                    proc.stdin.write("__EXIT__\n")
                    proc.stdin.flush()
                proc.wait(timeout=1.5)
            except Exception:
                proc.terminate()

    def speak(
        self,
        text: str,
        *,
        enable_barge_in: bool = False,
        barge_in_threshold: int = 1100,
        barge_in_min_frames: int = 2,
        sample_rate: int = 16000,
    ) -> bool:
        """Speak text via Windows SAPI; optionally monitor mic for voice barge-in.

        Returns True if playback was interrupted by barge-in/stop, False otherwise.
        """
        self.interrupt()
        self.state = VoiceState.SPEAKING
        self.clap_detector.set_tts_active(True)
        t0 = time.perf_counter()
        safe_text = text.replace('"', "'").replace("\n", " ").replace("\r", " ")
        interrupted = False

        # Prefer persistent warm SAPI worker when available
        if self._sapi_worker is not None and self._sapi_worker.poll() is None and self._sapi_worker.stdin:
            worker = self._sapi_worker
            try:
                worker.stdin.write(f"{safe_text}\n")
                worker.stdin.flush()
                self.last_timings["tts_start_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                done_evt = threading.Event()

                def _wait_done() -> None:
                    try:
                        if worker.stdout:
                            worker.stdout.readline()
                    finally:
                        done_evt.set()

                waiter = threading.Thread(target=_wait_done, daemon=True)
                waiter.start()

                if enable_barge_in and not self.muted:
                    try:
                        import numpy as np
                        import sounddevice as sd

                        chunk_samples = int(0.15 * sample_rate)
                        consecutive_hits = 0
                        with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16") as stream:
                            while not done_evt.is_set():
                                if self._stop_event.is_set() or self.muted:
                                    self.interrupt()
                                    interrupted = True
                                    break
                                data, _ = stream.read(chunk_samples)
                                if self.telemetry is not None:
                                    self.telemetry.update_from_pcm(data, sample_rate=sample_rate, source="mic")
                                peak = int(np.abs(data).max()) if len(data) else 0
                                if peak > self.last_barge_in_peak:
                                    self.last_barge_in_peak = peak
                                if peak >= barge_in_threshold:
                                    consecutive_hits += 1
                                    logger.debug(
                                        "Barge-in hit: peak=%d thresh=%d hits=%d",
                                        peak, barge_in_threshold, consecutive_hits,
                                    )
                                    if consecutive_hits >= max(1, int(barge_in_min_frames)):
                                        self.interrupt()
                                        interrupted = True
                                        break
                                else:
                                    consecutive_hits = 0
                    except Exception as exc:
                        self.last_error = f"barge_in_monitor: {type(exc).__name__}: {exc}"
                        logger.warning("Barge-in monitor unavailable: %s", self.last_error)

                if not interrupted:
                    done_evt.wait(timeout=30.0)
                if self.state == VoiceState.SPEAKING:
                    self.state = VoiceState.IDLE
                self.clap_detector.set_tts_active(False)
                self.last_timings["tts_total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
                return interrupted
            except Exception as exc:
                self.last_error = f"warm_tts_speak: {type(exc).__name__}: {exc}"
                logger.warning("Warm SAPI worker failed, falling back: %s", self.last_error)

        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            f'(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{safe_text}")'
        )
        self._tts_proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.last_timings["tts_start_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        if enable_barge_in and not self.muted:
            try:
                import numpy as np
                import sounddevice as sd

                chunk_samples = int(0.15 * sample_rate)
                consecutive_hits = 0
                with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16") as stream:
                    while self._tts_proc is not None and self._tts_proc.poll() is None:
                        if self._stop_event.is_set() or self.muted:
                            self.interrupt()
                            interrupted = True
                            break
                        data, _ = stream.read(chunk_samples)
                        peak = int(np.abs(data).max()) if len(data) else 0
                        if peak >= barge_in_threshold:
                            consecutive_hits += 1
                            if consecutive_hits >= max(1, int(barge_in_min_frames)):
                                self.interrupt()
                                interrupted = True
                                break
                        else:
                            consecutive_hits = 0
            except Exception as exc:
                self.last_error = f"barge_in_monitor: {type(exc).__name__}: {exc}"
                logger.warning("Barge-in monitor unavailable: %s", self.last_error)

        if self._tts_proc is not None:
            self._tts_proc.wait()
            self._tts_proc = None
        self.clap_detector.set_tts_active(False)
        if self.state == VoiceState.SPEAKING:
            self.state = VoiceState.IDLE
        self.last_timings["tts_total_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return interrupted

    def interrupt(self) -> None:
        """Immediately stop active TTS playback (barge-in)."""
        if self._tts_proc is not None and self._tts_proc.poll() is None:
            self._tts_proc.terminate()
            self._tts_proc = None
            self.state = VoiceState.INTERRUPTED
        with self._sapi_lock:
            worker = self._sapi_worker
            if worker is not None and worker.poll() is None and self.state == VoiceState.SPEAKING:
                try:
                    worker.terminate()
                except Exception:
                    pass
                self._sapi_worker = None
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
        silence_timeout_s: float = 0.7,
        max_duration_s: float = 8.0,
        energy_threshold: int = 350,
        fallback_languages: Sequence[str] = ("ta-IN",),
    ) -> str:
        """Capture real mic audio with silence-based VAD and transcribe via SpeechRecognition."""
        if self.muted:
            raise RuntimeError("Microphone is muted.")
        import numpy as np
        import sounddevice as sd
        import speech_recognition as sr

        chunk_samples = int(0.15 * sample_rate)
        max_chunks = max(1, int(max(duration_s, max_duration_s) / 0.15))
        silence_chunks_limit = max(1, int(silence_timeout_s / 0.15))

        t_cap = time.perf_counter()
        self.state = VoiceState.LISTENING
        chunks = []
        speech_started = False
        silence_chunks = 0

        with sd.InputStream(samplerate=sample_rate, channels=1, dtype="int16") as stream:
            for _ in range(max_chunks):
                if self.muted or self._stop_event.is_set():
                    break
                data, _ = stream.read(chunk_samples)
                if self.telemetry is not None:
                    self.telemetry.update_from_pcm(data, sample_rate=sample_rate, source="mic")
                if not speech_started and self.clap_detector.enabled:
                    clap = self.clap_detector.process_frame(data.tobytes())
                    if clap.detected:
                        self.state = VoiceState.SPEECH_DETECTED
                        return "__CLAP__"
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

        self.last_timings["capture_ms"] = round((time.perf_counter() - t_cap) * 1000, 2)
        if not speech_started or not chunks:
            self.state = VoiceState.IDLE
            return ""

        audio_bytes = np.concatenate(chunks, axis=0).tobytes()
        audio = sr.AudioData(audio_bytes, sample_rate, 2)
        self.state = VoiceState.TRANSCRIBING
        if self._recognizer is None:
            self._recognizer = sr.Recognizer()
        rec = self._recognizer

        primary_lang = normalize_language_code(language)
        candidates = [primary_lang] + [
            normalize_language_code(l) for l in fallback_languages if normalize_language_code(l) != primary_lang
        ]
        t_stt = time.perf_counter()
        try:
            for lang_code in candidates:
                try:
                    text = rec.recognize_google(audio, language=lang_code)
                    if text and text.strip():
                        self.last_timings["stt_ms"] = round((time.perf_counter() - t_stt) * 1000, 2)
                        return text.strip()
                except sr.UnknownValueError:
                    continue
            self.last_timings["stt_ms"] = round((time.perf_counter() - t_stt) * 1000, 2)
            return ""
        except Exception as exc:
            self.state = VoiceState.ERROR
            self.last_error = f"{type(exc).__name__}: {exc}"
            logger.warning("Speech recognition failed: %s", self.last_error)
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
                except Exception as exc:
                    self.last_error = f"{type(exc).__name__}: {exc}"
                    logger.warning("Hands-free voice loop error: %s", self.last_error)
                    self.state = VoiceState.ERROR
                    if on_state:
                        on_state(VoiceState.ERROR)
                    self._stop_event.wait(0.5)

        self._loop_thread = threading.Thread(target=_loop, daemon=True)
        self._loop_thread.start()

    def stop_always_on(self) -> None:
        self._stop_event.set()
        self.interrupt()
        self._loop_thread = None
