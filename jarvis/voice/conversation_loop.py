"""Continuous voice conversation loop with barge-in interruption and privacy controls."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from jarvis.core.brain import BrainReply, JarvisBrain
from jarvis.voice.audio_input import BaseAudioInput
from jarvis.voice.speech_recognition import BaseSpeechRecognizer
from jarvis.voice.text_to_speech import BaseTTS
from jarvis.voice.voice_activity import VoiceActivityDetector
from jarvis.voice.wake_word import LocalWakeWordDetector


class VoiceState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    SPEAKING = "SPEAKING"
    INTERRUPTED = "INTERRUPTED"
    ERROR = "ERROR"


@dataclass
class VoiceTurnResult:
    """Outcome of a single voice interaction turn."""

    transcript: str
    reply: Optional[BrainReply]
    state: VoiceState
    interrupted: bool = False


class VoiceConversationLoop:
    """Coordinates Listen -> Understand -> Respond -> Speak with barge-in."""

    def __init__(
        self,
        brain: JarvisBrain,
        audio_input: BaseAudioInput,
        stt: BaseSpeechRecognizer,
        tts: BaseTTS,
        vad: Optional[VoiceActivityDetector] = None,
        wake_word: Optional[LocalWakeWordDetector] = None,
        on_state_change: Optional[Callable[[VoiceState], None]] = None,
    ) -> None:
        self._brain = brain
        self._audio = audio_input
        self._stt = stt
        self._tts = tts
        self._vad = vad or VoiceActivityDetector()
        self._wake_word = wake_word or LocalWakeWordDetector()
        self._on_state_change = on_state_change
        self._state = VoiceState.IDLE
        self._running = False

    @property
    def state(self) -> VoiceState:
        return self._state

    @property
    def is_muted(self) -> bool:
        return self._audio.is_muted

    def _set_state(self, new_state: VoiceState) -> None:
        self._state = new_state
        if self._on_state_change is not None:
            self._on_state_change(new_state)

    def mute(self) -> None:
        """Mute microphone and wake-word detector."""
        self._audio.mute()
        self._wake_word.mute()

    def unmute(self) -> None:
        """Unmute microphone and wake-word detector."""
        self._audio.unmute()
        self._wake_word.unmute()

    async def interrupt(self) -> None:
        """Barge-in: stop TTS immediately and return to LISTENING."""
        if self._tts.is_speaking or self._state == VoiceState.SPEAKING:
            await self._tts.stop()
            self._set_state(VoiceState.INTERRUPTED)
        self._set_state(VoiceState.LISTENING)

    async def start(self) -> None:
        self._running = True
        await self._audio.start()
        self._set_state(VoiceState.LISTENING)

    async def stop(self) -> None:
        self._running = False
        await self._tts.stop()
        await self._audio.stop()
        self._set_state(VoiceState.IDLE)

    async def process_utterance_audio(self, pcm16_bytes: bytes) -> VoiceTurnResult:
        """Transcribe audio, query JarvisBrain, speak response, and return to LISTENING."""
        if self._audio.is_muted or self._tts.is_speaking:
            # Echo suppression & mute guard
            return VoiceTurnResult(transcript="", reply=None, state=self._state)

        if not pcm16_bytes:
            self._set_state(VoiceState.LISTENING)
            return VoiceTurnResult(transcript="", reply=None, state=self._state)

        self._set_state(VoiceState.PROCESSING)
        try:
            stt_res = await self._stt.transcribe(
                pcm16_bytes, sample_rate=self._audio.config.sample_rate
            )
            transcript = stt_res.text.strip()
            if not transcript:
                self._set_state(VoiceState.LISTENING)
                return VoiceTurnResult(transcript="", reply=None, state=self._state)

            return await self.process_text_turn(transcript)
        except Exception:
            self._set_state(VoiceState.ERROR)
            return VoiceTurnResult(transcript="", reply=None, state=VoiceState.ERROR)

    async def process_text_turn(self, transcript: str) -> VoiceTurnResult:
        """Process a recognized transcript through JarvisBrain and speak the reply."""
        self._set_state(VoiceState.PROCESSING)
        reply = await self._brain.respond(transcript)

        self._set_state(VoiceState.SPEAKING)
        await self._tts.speak(reply.text, language=reply.analysis.response_language)

        self._set_state(VoiceState.LISTENING)
        return VoiceTurnResult(
            transcript=transcript,
            reply=reply,
            state=self._state,
            interrupted=False,
        )
