import unittest
from jarvis.security.permission_governance import PermissionGovernance, RiskLevel


class TestStage68Security(unittest.TestCase):
    def test_permission_governance_risk_levels(self):
        gov = PermissionGovernance()
        self.assertEqual(RiskLevel.LOW.value, "low")
        self.assertEqual(RiskLevel.HIGH.value, "high")
        self.assertIsNotNone(gov)


if __name__ == "__main__":
    unittest.main()
