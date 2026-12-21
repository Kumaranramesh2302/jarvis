"""Tests for Stage 36: Permission Governance & Emergency Stop."""

import unittest

from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class TestSecurityGovernanceStage36(unittest.TestCase):
    def test_high_risk_and_emergency_stop(self) -> None:
        gov = PermissionGovernance()
        self.assertTrue(gov.authorize(RiskLevel.LOW))
        self.assertFalse(gov.authorize(RiskLevel.HIGH, confirmed=False))
        self.assertTrue(gov.authorize(RiskLevel.HIGH, confirmed=True))

        gov.trigger_emergency_stop()
        self.assertFalse(gov.authorize(RiskLevel.LOW))
