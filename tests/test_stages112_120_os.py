import os
import tempfile
import unittest
from jarvis.capabilities.registry import CapabilityDescriptor, UniversalCapabilityRegistry
from jarvis.security.permission_governance import RiskLevel
from jarvis.os.controller import PersonalOSController
from jarvis.autonomous.manager import AutonomousExecutionManager


class TestStages112To120OS(unittest.TestCase):
    def test_stage112_115_sandbox_file_workflow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            reg = UniversalCapabilityRegistry()
            target = os.path.join(tmpdir, "notes.txt")
            reg.register(
                CapabilityDescriptor(
                    capability_id="fs.write",
                    description="Write sandbox file",
                    permission="workspace.write",
                    risk=RiskLevel.LOW,
                    handler=lambda p: {"written": open(p["path"], "w", encoding="utf-8").write(p["text"])},
                )
            )
            res = reg.execute("fs.write", {"path": target, "text": "JARVIS Stage 115 verified"})
            self.assertEqual(res.status, "ok")
            self.assertTrue(os.path.exists(target))

    def test_stage116_120_personal_os_100_scenarios(self):
        os_ctrl = PersonalOSController()
        for i in range(100):
            lang_prompt = "Intha project-la pending tasks enna?" if i % 2 == 0 else f"Check task {i}"
            res = os_ctrl.handle_request(lang_prompt)
            self.assertTrue(res["plan_valid"])

    def test_stage117_recovery_after_restart(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db = os.path.join(tmpdir, "recovery.db")
            mgr1 = AutonomousExecutionManager(db)
            job = mgr1.create_job("long_task", max_retries=3)
            mgr1.save_checkpoint(job.job_id, {"step": 3})

            mgr2 = AutonomousExecutionManager(db)
            recovered = mgr2.list_recoverable_jobs()
            self.assertEqual(len(recovered), 1)
            self.assertEqual(recovered[0].checkpoint["step"], 3)


if __name__ == "__main__":
    unittest.main()
