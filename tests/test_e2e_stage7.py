"""End-to-End Integration Tests for JARVIS Stage 7 (Workflows A–F)."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jarvis.automation.executor import ActionExecutor, AuditLogger
from jarvis.automation.notifications import MockNotifier
from jarvis.automation.registry import ActionRegistry
from jarvis.automation.scheduler import MultilingualTimeParser, PersistentScheduler
from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.interface.unified_desktop import UnifiedDesktopController
from jarvis.observability.logging_config import redact_sensitive
from jarvis.voice.audio_input import MockAudioInput
from jarvis.voice.conversation_loop import VoiceConversationLoop
from jarvis.voice.speech_recognition import TextFallbackRecognizer
from jarvis.voice.text_to_speech import TextOnlyTTS

ROOT_DIR = Path(__file__).resolve().parent.parent


class TestE2EStage7(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    async def test_workflow_a_text_and_memory(self) -> None:
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(self.tmp_path / "mem.db"))
        brain = JarvisBrain(config=cfg)
        r1 = await brain.respond("Remember this: Stage 7 uses rotating logs.")
        self.assertIn("Saved to memory", r1.text)
        r2 = await brain.respond("What do you remember?")
        self.assertIn("rotating logs", r2.text)

    async def test_workflow_b_voice_pipeline(self) -> None:
        brain = JarvisBrain(JarvisConfig(provider_type="mock", memory_enabled=False))
        pcm = struct.pack("<480h", *([1000] * 480))
        loop = VoiceConversationLoop(
            brain=brain,
            audio_input=MockAudioInput(),
            stt=TextFallbackRecognizer(canned_text="Vanakkam Jarvis, epdi irukka?"),
            tts=TextOnlyTTS(),
        )
        await loop.start()
        res = await loop.process_utterance_audio(pcm)
        self.assertEqual(res.reply.analysis.response_language, "tanglish")
        await loop.stop()

    def test_workflow_c_automation_and_audit(self) -> None:
        audit = AuditLogger(log_path=self.tmp_path / "audit.jsonl")
        executor = ActionExecutor(ActionRegistry(workspace_root=self.tmp_path), audit)
        denied = executor.execute("create_file", {"path": "a.txt", "content": "x"})
        self.assertFalse(denied.success)
        self.assertTrue(denied.requires_confirmation)

        ok = executor.execute("system_info")
        self.assertTrue(ok.success)

    def test_workflow_d_reminder_persistence(self) -> None:
        now = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)
        parsed = MultilingualTimeParser().parse("Innum 10 minutes la remind pannu.", now=now)
        self.assertFalse(parsed.ambiguous)

        notifier = MockNotifier()
        sched1 = PersistentScheduler(db_path=self.tmp_path / "rem.db", notifier=notifier)
        sched1.create_reminder(parsed.message, parsed.due_at)

        sched2 = PersistentScheduler(db_path=self.tmp_path / "rem.db", notifier=notifier)
        delivered = sched2.check_due_reminders(now=now + timedelta(minutes=10))
        self.assertEqual(len(delivered), 1)
        self.assertEqual(len(notifier.sent), 1)

    async def test_workflow_e_unified_interface(self) -> None:
        brain = JarvisBrain(JarvisConfig(provider_type="mock", memory_enabled=False))
        sched = PersistentScheduler(db_path=self.tmp_path / "rem.db", notifier=MockNotifier())
        ctrl = UnifiedDesktopController(brain=brain, scheduler=sched)
        self.assertEqual(ctrl.switch_mode("voice"), "voice")
        self.assertEqual(ctrl.switch_mode("text"), "text")
        await ctrl.shutdown()
        self.assertFalse(ctrl.is_running)

    def test_workflow_f_doctor_json_offline_and_redaction(self) -> None:
        self.assertEqual(redact_sensitive("api_key=sk-1234567890abcdef"), "[REDACTED]")
        proc = subprocess.run(
            [sys.executable, str(ROOT_DIR / "main.py"), "--doctor", "--json", "--offline"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["overall_status"], "PASS")
        self.assertTrue(data["offline_mode"])
