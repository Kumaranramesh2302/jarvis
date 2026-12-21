import os
import tempfile
import unittest
from jarvis.reasoning.engine import AdvancedReasoningEngine
from jarvis.autonomous.manager import AutonomousExecutionManager
from jarvis.agents.bus import AgentCollaborationBus
from jarvis.conversation.orchestrator import ContextualConversationOrchestrator
from jarvis.voice.ambient import AmbientVoiceController
from jarvis.computer.controller import UniversalComputerController
from jarvis.integrations.webhook_manager import WebhookIntegrationManager
from jarvis.os.controller import PersonalOSController


class TestStage66AuditExpansion(unittest.TestCase):
    def test_reasoning_unknown_plan_raises(self):
        engine = AdvancedReasoningEngine()
        with self.assertRaises(KeyError):
            engine.verify_plan("plan_missing")
        self.assertIsNone(engine.get_plan("plan_missing"))

    def test_autonomous_retry_exhaustion_marks_failed(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = AutonomousExecutionManager(os.path.join(tmpdir, "auto.db"))
            job = mgr.create_job("sync", max_retries=2)
            j1 = mgr.record_failure(job.job_id, "err1")
            self.assertEqual(j1.status, "paused")
            j2 = mgr.record_failure(job.job_id, "err2")
            self.assertEqual(j2.status, "failed")
            self.assertEqual(len(mgr.list_recoverable_jobs()), 0)

    def test_agent_bus_validation_and_unregister(self):
        bus = AgentCollaborationBus()
        with self.assertRaises(ValueError):
            bus.register_agent("", lambda m: None)
        bus.register_agent("worker", lambda m: "ok")
        bus.unregister_agent("worker")
        with self.assertRaises(KeyError):
            bus.send("coord", "worker", "ping")

    def test_conversation_sliding_window_bounds(self):
        orch = ContextualConversationOrchestrator(max_turns=3)
        for i in range(5):
            orch.add_turn("user", f"Message {i}")
        self.assertEqual(orch.get_state()["turn_count"], 3)

    def test_ambient_voice_kill_switch_reset(self):
        ctrl = AmbientVoiceController()
        ctrl.activate_kill_switch()
        self.assertTrue(ctrl.status()["kill_switch_active"])
        ctrl.reset_kill_switch()
        ctrl.unmute()
        self.assertTrue(ctrl.start_listening())

    def test_computer_controller_dry_run_allowed(self):
        ctrl = UniversalComputerController()
        res = ctrl.execute_action("open_app", "calc", dry_run=True, approved=False)
        self.assertEqual(res["status"], "dry_run_ok")

    def test_webhook_unregistered_source_rejected(self):
        mgr = WebhookIntegrationManager()
        self.assertFalse(mgr.verify_signature("unknown", b"{}", "00"))

    def test_personal_os_tanglish_and_english_switch(self):
        os_ctrl = PersonalOSController()
        r1 = os_ctrl.handle_request("Vanakkam Jarvis, epdi irukka?")
        self.assertEqual(r1["language"], "tanglish")
        r2 = os_ctrl.handle_request("What is my current status?")
        self.assertEqual(r2["language"], "en")


if __name__ == "__main__":
    unittest.main()
