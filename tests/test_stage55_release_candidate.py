"""Tests for Stage 55: Complete System Integration & Release Candidate."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.config import JarvisConfig
from jarvis.core.intelligence_hub.hub import UnifiedIntelligenceHub
from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class TestStage55ReleaseCandidate(unittest.IsolatedAsyncioTestCase):
    async def test_release_candidate_core_journeys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = JarvisConfig(provider_type="mock", memory_db_path=str(Path(tmp) / "m.db"))
            hub = UnifiedIntelligenceHub.create_default(cfg)
            gov = PermissionGovernance()

            r1 = await hub.brain.respond("Vanakkam Jarvis, epdi irukka?")
            self.assertEqual(r1.analysis.response_language, "tanglish")

            r2 = await hub.brain.respond("Remember this: Stage 55 RC.")
            self.assertIn("Saved to memory", r2.text)

            self.assertFalse(gov.authorize(RiskLevel.HIGH, confirmed=False))
            self.assertTrue(gov.authorize(RiskLevel.HIGH, confirmed=True))
