"""Tests for Stage 35: Local AI Runtime & Provider Selection."""

import unittest

from jarvis.runtime.provider_selector import ProviderSelector


class TestRuntimeStage35(unittest.TestCase):
    def test_private_data_never_routes_to_cloud(self) -> None:
        ps = ProviderSelector()
        sel = ps.select(local_available=False, online_allowed=True, contains_private_data=True)
        self.assertEqual(sel.provider, "mock")
