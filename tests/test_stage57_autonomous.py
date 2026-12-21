import os
import tempfile
import unittest
from jarvis.autonomous.manager import AutonomousExecutionManager


class TestStage57Autonomous(unittest.TestCase):
    def test_checkpoint_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "autonomous.db")
            mgr = AutonomousExecutionManager(db_path)
            job = mgr.create_job("nightly_sync", max_retries=2)
            mgr.save_checkpoint(job.job_id, {"step": 2, "items_done": 15})

            mgr.record_failure(job.job_id, "Temporary network timeout")
            recovered = mgr.list_recoverable_jobs()
            self.assertEqual(len(recovered), 1)
            self.assertEqual(recovered[0].status, "paused")
            self.assertEqual(recovered[0].checkpoint["items_done"], 15)

            mgr.complete_job(job.job_id)
            self.assertEqual(len(mgr.list_recoverable_jobs()), 0)


if __name__ == "__main__":
    unittest.main()
