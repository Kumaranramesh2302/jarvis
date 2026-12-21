"""Automated tests for Stage 30: Unified Intelligence Hub."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.config import JarvisConfig
from jarvis.core.intelligence_hub.hub import UnifiedIntelligenceHub


class TestIntelligenceHubStage30(unittest.IsolatedAsyncioTestCase):
    async def test_unified_hub_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = JarvisConfig(
                provider_type="mock",
                memory_db_path=str(Path(tmp) / "mem.db"),
            )
            hub = UnifiedIntelligenceHub.create_default(cfg)
            reply = await hub.brain.respond("Vanakkam Jarvis, epdi irukka?")
            self.assertEqual(reply.analysis.response_language, "tanglish")
            self.assertTrue(hub.resilience.can_accept_task())
