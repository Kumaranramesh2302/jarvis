"""Tests for Stage 49: Connector Framework & OAuth State."""

import unittest

from jarvis.integrations.connector_framework import (
    ConnectorManifest,
    ConnectorRegistry,
    OAuthStateManager,
)


class TestStage49Connectors(unittest.TestCase):
    def test_registry_and_oauth_state(self) -> None:
        reg = ConnectorRegistry()
        reg.register(ConnectorManifest("gcal", "calendar", "oauth2", ("calendar.readonly",)))
        self.assertIsNotNone(reg.get("gcal"))

        oa = OAuthStateManager()
        st = oa.create_state()
        self.assertTrue(oa.consume_state(st))
        self.assertFalse(oa.consume_state(st))
