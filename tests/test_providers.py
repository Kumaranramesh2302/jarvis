"""Tests for AI providers and error handling."""

import unittest

from jarvis.intelligence.cloud_provider import CloudProvider
from jarvis.intelligence.local_provider import LocalProvider
from jarvis.intelligence.provider import (
    MissingCredentialsError,
    MockProvider,
    ProviderError,
)


class TestProviders(unittest.IsolatedAsyncioTestCase):
    async def test_mock_provider_english(self) -> None:
        provider = MockProvider()
        resp = await provider.generate(
            [
                {"role": "system", "content": "Respond in clear English."},
                {"role": "user", "content": "What is AI?"},
            ]
        )
        self.assertEqual(resp.provider, "mock")
        self.assertIn("What is AI?", resp.content)

    async def test_cloud_provider_missing_credentials(self) -> None:
        provider = CloudProvider(api_key=None)
        with self.assertRaises(MissingCredentialsError):
            await provider.generate([{"role": "user", "content": "Hello"}])

    async def test_local_provider_unreachable_graceful_error(self) -> None:
        provider = LocalProvider(base_url="http://127.0.0.1:59999", timeout=0.5)
        with self.assertRaises(ProviderError):
            await provider.generate([{"role": "user", "content": "Hello"}])
