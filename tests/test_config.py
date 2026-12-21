"""Tests for configuration loading and validation."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.core.config import ConfigError, JarvisConfig


class TestConfig(unittest.TestCase):
    def test_default_config_validates(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            cfg = JarvisConfig.from_env(env_file=Path("__nonexistent_test__.env"))
        self.assertEqual(cfg.provider_type, "mock")
        self.assertEqual(cfg.default_language, "auto")
        self.assertEqual(cfg.max_context_turns, 12)

    def test_invalid_provider_raises(self) -> None:
        with patch.dict(os.environ, {"JARVIS_PROVIDER": "invalid_ai"}, clear=True):
            with self.assertRaises(ConfigError):
                JarvisConfig.from_env()

    def test_invalid_language_raises(self) -> None:
        with patch.dict(os.environ, {"JARVIS_DEFAULT_LANGUAGE": "french"}, clear=True):
            with self.assertRaises(ConfigError):
                JarvisConfig.from_env()

    def test_invalid_timeout_raises(self) -> None:
        with patch.dict(os.environ, {"JARVIS_TIMEOUT": "-5"}, clear=True):
            with self.assertRaises(ConfigError):
                JarvisConfig.from_env()

    def test_invalid_url_raises(self) -> None:
        with patch.dict(os.environ, {"JARVIS_LOCAL_URL": "ftp://localhost"}, clear=True):
            with self.assertRaises(ConfigError):
                JarvisConfig.from_env()
