"""Stage 167: Real Autonomous Action Execution Engine Tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from jarvis.assistant.action_engine import ActionExecutionEngine
from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.security.permissions import PermissionManager


class TestStage167ActionEngine(unittest.TestCase):
    def test_create_folder_write_read_search_and_refuse_delete(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            pa = PersonalAssistantCoordinator(data_dir=ws / "data")
            perms = PermissionManager()
            perms.grant("file")
            eng = ActionExecutionEngine(pa, perms, workspace_root=ws)

            # 1. Create real folder
            r_dir = eng.execute("Create a folder called Projects")
            self.assertTrue(r_dir.handled)
            self.assertTrue(r_dir.verified)
            self.assertTrue((ws / "Projects").is_dir())

            # 2. Write & read real file
            f = ws / "Projects" / "note.txt"
            w = pa.windows.write_text_file(f, "JARVIS Stage 167")
            self.assertTrue(w["written"])
            rd = pa.windows.read_text_file(f)
            self.assertEqual(rd["content"], "JARVIS Stage 167")

            # 3. Search real file
            r_find = eng.execute("Find my .txt files")
            self.assertTrue(r_find.handled)
            self.assertTrue(r_find.verified)
            self.assertIn("1 matching file", r_find.message)

            # 4. Refuse unauthorized destructive delete
            r_del = eng.execute("Delete file Projects/note.txt")
            self.assertTrue(r_del.handled)
            self.assertFalse(r_del.verified)
            self.assertTrue(f.is_file())

    def test_multistep_workflow_and_ordinary_chat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            pa = PersonalAssistantCoordinator(data_dir=ws / "data")
            perms = PermissionManager()
            perms.grant("file")
            perms.grant("browser")
            eng = ActionExecutionEngine(pa, perms, workspace_root=ws)

            # Multi-step: folder + google search + reminder
            r = eng.execute("Create folder Demo and Google-la Python internships search pannu and remind me in 5 min")
            self.assertTrue(r.handled)
            self.assertTrue(r.verified)
            self.assertTrue((ws / "Demo").is_dir())
            self.assertEqual(len(pa.scheduler.list_reminders()), 1)

            # Ordinary chat must NOT be intercepted
            r_chat = eng.execute("What is the meaning of life?")
            self.assertFalse(r_chat.handled)

    def test_outside_workspace_path_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            pa = PersonalAssistantCoordinator(data_dir=ws / "data")
            perms = PermissionManager()
            perms.grant("file")
            eng = ActionExecutionEngine(pa, perms, workspace_root=ws)

            r = eng.execute("Create a folder called ../escape_dir")
            self.assertTrue(r.handled)
            self.assertFalse(r.verified)


if __name__ == "__main__":
    unittest.main()
