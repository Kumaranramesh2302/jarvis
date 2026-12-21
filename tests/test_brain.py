"""Tests for JarvisBrain orchestration."""

import unittest

from jarvis.core.brain import JarvisBrain
from jarvis.core.config import JarvisConfig
from jarvis.intelligence.cloud_provider import CloudProvider


class TestJarvisBrain(unittest.IsolatedAsyncioTestCase):
    async def test_brain_maintains_context_across_turns(self) -> None:
        cfg = JarvisConfig(provider_type="mock", max_context_turns=5)
        brain = JarvisBrain(config=cfg)

        r1 = await brain.respond("Vanakkam Jarvis, epdi irukka?")
        self.assertIsNone(r1.error)
        self.assertEqual(r1.analysis.response_language, "tanglish")
        self.assertEqual(brain.turn_count(), 2)

        r2 = await brain.respond("What is artificial intelligence?")
        self.assertIsNone(r2.error)
        self.assertEqual(r2.analysis.response_language, "english")
        self.assertEqual(brain.turn_count(), 4)

    async def test_brain_handles_missing_cloud_credentials_gracefully(self) -> None:
        cfg = JarvisConfig(provider_type="cloud", cloud_api_key=None)
        brain = JarvisBrain(config=cfg, provider=CloudProvider(api_key=None))
        reply = await brain.respond("Hello")
        self.assertIsNotNone(reply.error)
        self.assertIn("Provider Error", reply.text)
        self.assertEqual(brain.turn_count(), 0)
