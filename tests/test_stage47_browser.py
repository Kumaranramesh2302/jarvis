"""Tests for Stage 47: Advanced Browser Intelligence."""

import unittest

from jarvis.browser.browser_engine import BrowserEngine


class TestStage47Browser(unittest.TestCase):
    def test_url_validation_and_form_confirmation(self) -> None:
        be = BrowserEngine()
        self.assertFalse(be.validate_url("javascript:alert(1)"))
        self.assertTrue(be.validate_url("https://example.com"))

        with self.assertRaises(PermissionError):
            be.submit_form("https://example.com/form", confirmed=False)
        self.assertIn("authorized", be.submit_form("https://example.com/form", confirmed=True))
