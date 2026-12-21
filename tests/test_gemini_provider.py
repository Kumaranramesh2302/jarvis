"""Unit tests for the zero-cost GeminiProvider and configuration."""

from __future__ import annotations

import asyncio
import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from jarvis.core.brain import build_provider
from jarvis.core.config import JarvisConfig
from jarvis.intelligence.gemini_provider import (
    DEFAULT_GEMINI_MODEL,
    GeminiProvider,
    QuotaExceededError,
)
from jarvis.intelligence.provider import MissingCredentialsError, ProviderError


class TestGeminiProvider(unittest.TestCase):
    def test_rejects_paid_or_unknown_model(self) -> None:
        with self.assertRaises(ProviderError):
            GeminiProvider(api_key="test-key", model="gemini-1.5-pro")

    def test_missing_api_key_raises_credentials_error(self) -> None:
        provider = GeminiProvider(api_key="")
        with self.assertRaises(MissingCredentialsError):
            asyncio.run(provider.generate([{"role": "user", "content": "hi"}]))

    def test_quota_exhausted_raises_hard_failure(self) -> None:
        provider = GeminiProvider(api_key="test-key", max_retries=2)
        err = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            code=429,
            msg="Too Many Requests",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b'{"error":{"status":"RESOURCE_EXHAUSTED"}}'),
        )
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(QuotaExceededError):
                asyncio.run(provider.generate([{"role": "user", "content": "hi"}]))

    def test_invalid_key_raises_without_exposing_secret(self) -> None:
        secret = "AIzaSySecretTestKey12345"
        provider = GeminiProvider(api_key=secret, max_retries=2)
        err = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            code=403,
            msg="Forbidden",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b'{"error":{"status":"API_KEY_INVALID"}}'),
        )
        with patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(ProviderError) as ctx:
                asyncio.run(provider.generate([{"role": "user", "content": "hi"}]))
        self.assertNotIn(secret, str(ctx.exception))

    def test_successful_generation_parses_response(self) -> None:
        provider = GeminiProvider(api_key="test-key")
        body = json.dumps(
            {
                "candidates": [{"content": {"parts": [{"text": "Vanakkam!"}]}}],
                "usageMetadata": {"totalTokenCount": 12},
            }
        ).encode("utf-8")

        class _FakeResp:
            def __enter__(self) -> "_FakeResp":
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def read(self) -> bytes:
                return body

        with patch("urllib.request.urlopen", return_value=_FakeResp()):
            resp = asyncio.run(
                provider.generate(
                    [
                        {"role": "system", "content": "Be helpful."},
                        {"role": "user", "content": "Hello"},
                    ]
                )
            )
        self.assertEqual(resp.content, "Vanakkam!")
        self.assertEqual(resp.provider, "gemini")
        self.assertEqual(resp.model, DEFAULT_GEMINI_MODEL)

    def test_config_and_build_provider_for_gemini(self) -> None:
        cfg = JarvisConfig(
            provider_type="gemini",
            gemini_api_key="test-key",
            gemini_model=DEFAULT_GEMINI_MODEL,
        )
        cfg.validate()
        prov = build_provider(cfg)
        self.assertIsInstance(prov, GeminiProvider)
        self.assertEqual(prov.name, "gemini")


if __name__ == "__main__":
    unittest.main()
