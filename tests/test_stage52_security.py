"""Tests for Stage 52: Privacy Exporter."""

import tempfile
import unittest
from pathlib import Path

from jarvis.memory.manager import MemoryManager
from jarvis.security.privacy_exporter import PrivacyExporter


class TestStage52Security(unittest.TestCase):
    def test_export_memories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mm = MemoryManager(Path(tmp) / "m.db")
            mm.handle_command("Remember this: Prefer Tamil.")
            out = PrivacyExporter().export_memories_json(mm)
            self.assertIn("Prefer Tamil", out)
