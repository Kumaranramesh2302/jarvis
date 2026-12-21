import concurrent.futures
import os
import tempfile
import unittest
from jarvis.agents.bus import AgentCollaborationBus
from jarvis.autonomous.manager import AutonomousExecutionManager


class TestStage74LoadConcurrency(unittest.TestCase):
    def test_concurrent_agent_dispatch(self):
        bus = AgentCollaborationBus()
        bus.register_agent("echo", lambda m: m.payload["i"])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(bus.send, "tester", "echo", "ping", {"i": i}) for i in range(20)]
            results = [f.result() for f in futures]
        self.assertEqual(sorted(results), list(range(20)))

    def test_concurrent_autonomous_job_creation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mgr = AutonomousExecutionManager(os.path.join(tmpdir, "jobs.db"))
            jobs = [mgr.create_job(f"job_{i}") for i in range(10)]
            self.assertEqual(len(jobs), 10)
            self.assertEqual(len(mgr.list_recoverable_jobs()), 10)


if __name__ == "__main__":
    unittest.main()
