import asyncio
import os
import tempfile
import unittest
from jarvis.core.brain import JarvisBrain, build_provider
from jarvis.core.config import JarvisConfig
from jarvis.intelligence.cloud_provider import CloudProvider
from jarvis.intelligence.local_provider import LocalProvider
from jarvis.intelligence.provider import MockProvider
from jarvis.memory.manager import MemoryManager
from jarvis.intelligence.planner import TaskPlanner


class TestStage126RealAIE2E(unittest.TestCase):
    def test_provider_selection_mock_vs_real(self):
        self.assertIsInstance(build_provider(JarvisConfig(provider_type="mock")), MockProvider)
        self.assertIsInstance(build_provider(JarvisConfig(provider_type="local")), LocalProvider)
        self.assertIsInstance(build_provider(JarvisConfig(provider_type="cloud")), CloudProvider)

    def test_multilingual_and_multi_turn_brain(self):
        brain = JarvisBrain(JarvisConfig(provider_type="mock"))
        r_en = asyncio.run(brain.respond("What is artificial intelligence?"))
        self.assertEqual(r_en.analysis.primary_language, "english")
        r_ta = asyncio.run(brain.respond("வணக்கம் ஜார்விஸ்"))
        self.assertEqual(r_ta.analysis.primary_language, "tamil")
        r_tg = asyncio.run(brain.respond("Intha Python code la error irukka?"))
        self.assertEqual(r_tg.analysis.primary_language, "tanglish")

    def test_persistent_memory_across_restart(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "jarvis_memory.db")
            mm1 = MemoryManager(db_path=db_path)
            res = mm1.handle_command("Remember that I am learning Python.")
            self.assertTrue(res.handled)
            listed1 = mm1.handle_command("Show my saved memories.")
            self.assertTrue(any("Python" in r.content for r in listed1.records))

            # Simulate restart with a fresh MemoryManager pointing to the same SQLite DB
            mm2 = MemoryManager(db_path=db_path)
            listed2 = mm2.handle_command("Show my saved memories.")
            self.assertTrue(any("Python" in r.content for r in listed2.records))

    def test_task_planning_and_missing_cloud_credentials(self):
        planner = TaskPlanner()
        plan = planner.create_plan("Organize my project and create a study timetable")
        self.assertGreaterEqual(len(plan.steps), 1)

        brain_cloud = JarvisBrain(JarvisConfig(provider_type="cloud", cloud_api_key=""))
        reply = asyncio.run(brain_cloud.respond("Hello"))
        self.assertIsNotNone(reply.error)


if __name__ == "__main__":
    unittest.main()
