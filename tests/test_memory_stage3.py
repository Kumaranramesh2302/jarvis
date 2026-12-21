"""Automated tests for Stage 3: Persistent Memory."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.memory.manager import MemoryManager
from jarvis.memory.storage import MemoryStorageError, SQLiteMemoryStorage


class TestPersistentMemory(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_memory.db"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    async def test_explicit_save_retrieve_update_delete_and_persistence(self) -> None:
        # Session 1: Save explicitly
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(self.db_path))
        brain1 = JarvisBrain(config=cfg)
        r_save = await brain1.respond(
            "Jarvis, Q-Simutron project oda backend Node.js use pannirukkom. Idha remember panniko."
        )
        self.assertIn("Saved to memory #1", r_save.text)
        self.assertIn("Q-Simutron", r_save.text)

        # Session 2: New Brain instance simulates app restart
        brain2 = JarvisBrain(config=cfg)
        r_list = await brain2.respond("Show my saved memories")
        self.assertIn("Q-Simutron", r_list.text)
        self.assertIn("Node.js", r_list.text)

        # Update
        r_upd = await brain2.respond("Update memory 1 to Q-Simutron project backend uses FastAPI")
        self.assertIn("Updated memory #1", r_upd.text)

        # Delete
        r_del = await brain2.respond("Delete memory 1")
        self.assertIn("Deleted memory #1", r_del.text)

        # Verify deletion
        r_del_again = await brain2.respond("Delete memory 1")
        self.assertIn("not found", r_del_again.text)

    async def test_no_automatic_saving_without_permission(self) -> None:
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(self.db_path))
        brain = JarvisBrain(config=cfg)
        await brain.respond("What is artificial intelligence?")
        await brain.respond("Vanakkam Jarvis, epdi irukka?")
        r_list = await brain.respond("Show my saved memories")
        self.assertIn("No saved memories found", r_list.text)

    async def test_tamil_english_tanglish_memory_commands(self) -> None:
        mm = MemoryManager(db_path=self.db_path)
        res_en = mm.handle_command("Remember this: I prefer concise answers.")
        self.assertTrue(res_en.handled)
        self.assertIn("Saved to memory", res_en.message)

        res_ta = mm.handle_command("இதை நினைவில் வைத்துக்கொள்: எனக்கு தமிழ் பிடிக்கும்.")
        self.assertTrue(res_ta.handled)
        self.assertIn("Saved to memory", res_ta.message)

        res_tg = mm.handle_command("Idha nyabagam vachiko: Naan Python developer.")
        self.assertTrue(res_tg.handled)
        self.assertIn("Saved to memory", res_tg.message)

    def test_project_isolation(self) -> None:
        mm = MemoryManager(db_path=self.db_path)
        mm.handle_command("Remember this: Alpha project uses PostgreSQL.")
        mm.handle_command("Remember this: Beta project uses MongoDB.")

        alpha_hits = mm.retrieve_for_prompt("What database does Alpha project use?")
        self.assertEqual(len(alpha_hits), 1)
        self.assertIn("PostgreSQL", alpha_hits[0].content)

        beta_hits = mm.retrieve_for_prompt("What database does Beta project use?")
        self.assertEqual(len(beta_hits), 1)
        self.assertIn("MongoDB", beta_hits[0].content)

    def test_secret_blocking_and_pause_resume(self) -> None:
        mm = MemoryManager(db_path=self.db_path)
        res_secret = mm.handle_command("Remember this: api_key=sk-1234567890abcdef")
        self.assertIn("cannot save passwords, API keys, or secrets", res_secret.message)

        mm.handle_command("Pause memory")
        self.assertTrue(mm.is_paused)
        res_paused = mm.handle_command("Remember this: I like coffee.")
        self.assertIn("paused", res_paused.message)

        mm.handle_command("Resume memory")
        self.assertFalse(mm.is_paused)

    def test_corrupted_database_raises_storage_error(self) -> None:
        self.db_path.write_text("not a valid sqlite file", encoding="utf-8")
        with self.assertRaises(MemoryStorageError):
            SQLiteMemoryStorage(db_path=self.db_path)
