"""Tests for Stage 32: Context Continuity & Provenance."""

import tempfile
import unittest
from pathlib import Path

from jarvis.memory.context_reconstruction import ContextReconstructor
from jarvis.memory.manager import MemoryManager


class TestContextContinuityStage32(unittest.TestCase):
    def test_reconstruct_project_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mm = MemoryManager(Path(tmp) / "m.db")
            mm.handle_command("Remember this: Phoenix project uses Python 3.11.")
            ctx = ContextReconstructor(mm).reconstruct("Phoenix")
            self.assertEqual(len(ctx.memories), 1)
            self.assertIn("Phoenix", ctx.explanation)
