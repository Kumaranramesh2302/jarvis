"""Lightweight Voice UI for JARVIS (Stage 2)."""

from __future__ import annotations

import asyncio
from typing import Optional

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.voice.audio_input import AudioInputError, MicrophoneAudioInput, MockAudioInput
from jarvis.voice.conversation_loop import VoiceConversationLoop, VoiceState
from jarvis.voice.speech_recognition import TextFallbackRecognizer
from jarvis.voice.text_to_speech import TTSConfig, build_tts
from jarvis.voice.wake_word import LocalWakeWordDetector


class VoiceUI:
    """Lightweight terminal-based Voice UI with clear state & privacy indicators."""

    def __init__(self, loop: VoiceConversationLoop, wake_word: LocalWakeWordDetector) -> None:
        self._loop = loop
        self._wake_word = wake_word

    def render_status(
        self,
        transcript: str = "",
        response: str = "",
        error: Optional[str] = None,
    ) -> str:
        mic_status = "MUTED" if self._loop.is_muted else "ACTIVE"
        ww_status = (
            "ACOUSTIC" if self._wake_word.is_acoustic_model_available else "TRANSCRIPT-LOCAL"
        )
        lines = [
            f"[STATE: {self._loop.state.value}] | [MIC: {mic_status}] | [WAKE-WORD: {ww_status}]",
        ]
        if transcript:
            lines.append(f"  Transcript : {transcript}")
        if response:
            lines.append(f"  JARVIS     : {response}")
        if error:
            lines.append(f"  Error      : {error}")
        return "\n".join(lines)

    async def run(self) -> None:
        print("=" * 60)
        print("  JARVIS — Stage 2 Voice Intelligence")
        print("  Controls: /start | /stop | /mute | /unmute | /interrupt | /exit")
        print("  (Or type any text / 'Hey Jarvis ...' to simulate voice input)")
        print("=" * 60)

        try:
            await self._loop.start()
        except AudioInputError as exc:
            print(f"[FALLBACK] {exc} — continuing in text-assisted voice mode.")

        print(self.render_status())

        while True:
            try:
                user_input = await asyncio.to_thread(input, "\nVoice/Text> ")
            except (EOFError, KeyboardInterrupt):
                await self._loop.stop()
                print("\nJARVIS: Voice session ended.")
                break

            cmd = user_input.strip()
            if not cmd:
                continue

            lower = cmd.lower()
            if lower in ("/exit", "/quit"):
                await self._loop.stop()
                print("JARVIS: Goodbye!")
                break
            if lower == "/mute":
                self._loop.mute()
                print(self.render_status())
                continue
            if lower == "/unmute":
                self._loop.unmute()
                print(self.render_status())
                continue
            if lower == "/stop":
                await self._loop.stop()
                print(self.render_status())
                continue
            if lower == "/start":
                try:
                    await self._loop.start()
                except AudioInputError as exc:
                    print(self.render_status(error=str(exc)))
                    continue
                print(self.render_status())
                continue
            if lower == "/interrupt":
                await self._loop.interrupt()
                print(self.render_status())
                continue

            if self._loop.is_muted:
                print(self.render_status(error="Microphone is muted. Use /unmute first."))
                continue

            result = await self._loop.process_text_turn(cmd)
            reply_text = result.reply.text if result.reply else ""
            print(self.render_status(transcript=result.transcript, response=reply_text))


def launch_voice_ui(text_only_tts: bool = False) -> int:
    """Initialize and run the Stage 2 Voice UI."""
    config = JarvisConfig.from_env()
    brain = JarvisBrain(config=config)
    wake_word = LocalWakeWordDetector()

    try:
        audio_input = MicrophoneAudioInput()
    except Exception:
        audio_input = MockAudioInput()

    stt = TextFallbackRecognizer()
    tts = build_tts(TTSConfig(text_only=text_only_tts))
    loop = VoiceConversationLoop(
        brain=brain,
        audio_input=audio_input,
        stt=stt,
        tts=tts,
        wake_word=wake_word,
    )
    ui = VoiceUI(loop=loop, wake_word=wake_word)
    asyncio.run(ui.run())
    return 0
