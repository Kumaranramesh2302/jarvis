import hashlib
import hmac
import os
import tempfile
import unittest
from jarvis.backend.supabase_client import EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF
from jarvis.integrations.webhook_manager import WebhookIntegrationManager
from jarvis.autonomous.manager import AutonomousExecutionManager
from jarvis.reasoning.engine import AdvancedReasoningEngine
from jarvis.agents.bus import AgentCollaborationBus


class TestStages80To85Integration(unittest.TestCase):
    def test_stage81_supabase_project_isolation(self):
        self.assertEqual(EXPECTED_JARVIS_REF, "yoceiahrvhazzrmytcwy")
        self.assertEqual(FORBIDDEN_QSIMUTRON_REF, "eprgqndgxuycxqnbfznb")

    def test_stage82_oauth_webhook_hmac_isolation(self):
        mgr = WebhookIntegrationManager()
        mgr.register_source("calendar", "cal_secret")
        body = b'{"event":"sync"}'
        sig = hmac.new(b"cal_secret", body, hashlib.sha256).hexdigest()
        ev = mgr.ingest_event("calendar", "sync", body, sig, {"event": "sync"})
        self.assertTrue(ev.verified)

    def test_stage83_autonomous_execution_recovery(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = AutonomousExecutionManager(os.path.join(tmpdir, "exec.db"))
            job = mgr.create_job("workflow_83", max_retries=2)
            mgr.save_checkpoint(job.job_id, {"step": 1})
            mgr.record_failure(job.job_id, "transient")
            self.assertEqual(len(mgr.list_recoverable_jobs()), 1)
            mgr.complete_job(job.job_id)
            self.assertEqual(len(mgr.list_recoverable_jobs()), 0)

    def test_stage84_reasoning_plan_verification(self):
        engine = AdvancedReasoningEngine()
        plan = engine.decompose_goal("Verify memory consistency", {"project": "jarvis"})
        res = engine.verify_plan(plan.plan_id)
        self.assertTrue(res["valid"])

    def test_stage85_multi_agent_coordination(self):
        bus = AgentCollaborationBus()
        bus.register_agent("auditor", lambda m: {"ok": True, "topic": m.topic})
        out = bus.send("coord", "auditor", "audit_check", {})
        self.assertTrue(out["ok"])


if __name__ == "__main__":
    unittest.main()
