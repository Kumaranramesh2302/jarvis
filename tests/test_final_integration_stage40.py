"""Tests for Stage 40: Final Unified Integration."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.config import JarvisConfig
from jarvis.core.intelligence_hub.hub import UnifiedIntelligenceHub
from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class TestFinalIntegrationStage40(unittest.IsolatedAsyncioTestCase):
    async def test_unified_hub_and_governance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = JarvisConfig(provider_type="mock", memory_db_path=str(Path(tmp) / "m.db"))
            hub = UnifiedIntelligenceHub.create_default(cfg)
            gov = PermissionGovernance()

            self.assertTrue(gov.authorize(RiskLevel.LOW))
            r = await hub.brain.respond("Intha project-la pending tasks enna?")
            self.assertEqual(r.analysis.response_language, "tanglish")
