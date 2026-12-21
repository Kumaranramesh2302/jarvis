"""Automated tests for Stage 2: Voice Intelligence."""

import struct
import unittest

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.voice.audio_input import AudioConfig, AudioInputError, MicrophoneAudioInput, MockAudioInput
from jarvis.voice.conversation_loop import VoiceConversationLoop, VoiceState
from jarvis.voice.speech_recognition import LocalWhisperRecognizer, STTError, TextFallbackRecognizer
from jarvis.voice.text_to_speech import TTSConfig, TextOnlyTTS, build_tts
from jarvis.voice.voice_activity import VoiceActivityDetector
from jarvis.voice.wake_word import LocalWakeWordDetector


def _pcm_frame(amplitude: int, samples: int = 480) -> bytes:
    return struct.pack(f"<{samples}h", *([amplitude] * samples))


class TestAudioAndVAD(unittest.IsolatedAsyncioTestCase):
    async def test_mock_audio_mute_and_privacy(self) -> None:
        cfg = AudioConfig(save_audio=False)
        self.assertFalse(cfg.save_audio)
        audio = MockAudioInput(frames=[_pcm_frame(1000)], config=cfg)
        await audio.start()
        audio.mute()
        self.assertIsNone(await audio.read_frame())
        audio.unmute()
        frame = await audio.read_frame()
        self.assertIsNotNone(frame)
        await audio.stop()

    async def test_microphone_missing_dependency_raises_gracefully(self) -> None:
        import sys
        from unittest.mock import patch

        mic = MicrophoneAudioInput()
        with patch.dict(sys.modules, {"sounddevice": None}):
            with self.assertRaises(AudioInputError):
                await mic.start()

    def test_vad_speech_and_silence_hangover(self) -> None:
        vad = VoiceActivityDetector(energy_threshold=300.0, hangover_frames=2)
        r_speech = vad.process_frame(_pcm_frame(1000))
        self.assertTrue(r_speech.is_speech)
        self.assertFalse(r_speech.speech_ended)

        r_hang1 = vad.process_frame(_pcm_frame(10))
        self.assertTrue(r_hang1.is_speech)
        self.assertFalse(r_hang1.speech_ended)

        r_hang2 = vad.process_frame(_pcm_frame(10))
        self.assertFalse(r_hang2.is_speech)
        self.assertTrue(r_hang2.speech_ended)


class TestWakeWordAndSTT(unittest.IsolatedAsyncioTestCase):
    def test_wake_word_detection_and_mute(self) -> None:
        ww = LocalWakeWordDetector(cooldown_seconds=5.0)
        res1 = ww.detect_text("Hey Jarvis, what time is it?")
        self.assertTrue(res1.detected)

        # Cooldown prevents immediate false re-trigger
        res_cd = ww.detect_text("Hey Jarvis")
        self.assertFalse(res_cd.detected)
        self.assertEqual(res_cd.source, "cooldown")

        ww.mute()
        res_muted = ww.detect_text("Hey Jarvis")
        self.assertFalse(res_muted.detected)
        self.assertEqual(res_muted.source, "muted")

    async def test_stt_missing_whisper_and_text_fallback(self) -> None:
        whisper = LocalWhisperRecognizer()
        with self.assertRaises(STTError):
            await whisper.transcribe(_pcm_frame(500))

        fallback = TextFallbackRecognizer(canned_text="Vanakkam Jarvis, epdi irukka?")
        res = await fallback.transcribe(_pcm_frame(500))
        self.assertEqual(res.text, "Vanakkam Jarvis, epdi irukka?")
        self.assertEqual(res.backend, "text_fallback")


class TestTTSAndConversationLoop(unittest.IsolatedAsyncioTestCase):
    async def test_tts_text_only_fallback(self) -> None:
        tts = build_tts(TTSConfig(text_only=True, rate=2, volume=80))
        self.assertIsInstance(tts, TextOnlyTTS)
        await tts.speak("வணக்கம்", language="tamil")
        self.assertFalse(tts.is_speaking)

    async def test_conversation_loop_tamil_english_tanglish(self) -> None:
        brain = JarvisBrain(JarvisConfig(provider_type="mock"))
        audio = MockAudioInput()
        stt = TextFallbackRecognizer(canned_text="Intha Python code la error irukka?")
        tts = TextOnlyTTS()
        states = []
        loop = VoiceConversationLoop(
            brain=brain,
            audio_input=audio,
            stt=stt,
            tts=tts,
            on_state_change=states.append,
        )

        await loop.start()
        self.assertEqual(loop.state, VoiceState.LISTENING)

        res1 = await loop.process_utterance_audio(_pcm_frame(1000))
        self.assertEqual(res1.reply.analysis.response_language, "tanglish")
        self.assertEqual(loop.state, VoiceState.LISTENING)

        res2 = await loop.process_text_turn("வணக்கம் ஜார்விஸ்")
        self.assertEqual(res2.reply.analysis.response_language, "tamil")

        res3 = await loop.process_text_turn("What is AI?")
        self.assertEqual(res3.reply.analysis.response_language, "english")

        await loop.stop()
        self.assertEqual(loop.state, VoiceState.IDLE)

    async def test_barge_in_interruption(self) -> None:
        brain = JarvisBrain(JarvisConfig(provider_type="mock"))
        audio = MockAudioInput()
        stt = TextFallbackRecognizer()
        tts = TextOnlyTTS()
        states = []
        loop = VoiceConversationLoop(
            brain=brain,
            audio_input=audio,
            stt=stt,
            tts=tts,
            on_state_change=states.append,
        )
        await loop.start()
        tts._speaking = True
        loop._set_state(VoiceState.SPEAKING)
        await loop.interrupt()
        self.assertIn(VoiceState.INTERRUPTED, states)
        self.assertEqual(loop.state, VoiceState.LISTENING)
        self.assertFalse(tts.is_speaking)
