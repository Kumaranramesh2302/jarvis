import unittest
from jarvis.capabilities.registry import CapabilityDescriptor, UniversalCapabilityRegistry
from jarvis.security.permission_governance import RiskLevel


class TestStage111Capabilities(unittest.TestCase):
    def test_registration_permission_revocation_and_risk_gate(self):
        reg = UniversalCapabilityRegistry()
        reg.register(
            CapabilityDescriptor(
                capability_id="file.read",
                description="Read workspace file",
                permission="workspace.read",
                risk=RiskLevel.LOW,
                handler=lambda p: {"path": p.get("path", "")},
            )
        )
        reg.register(
            CapabilityDescriptor(
                capability_id="file.delete",
                description="Delete workspace file",
                permission="workspace.write",
                risk=RiskLevel.HIGH,
                handler=lambda p: {"deleted": True},
            )
        )
        self.assertEqual(reg.execute("unknown.tool").status, "rejected")
        self.assertEqual(reg.execute("file.read", {"path": "a.txt"}).status, "ok")
        self.assertEqual(reg.execute("file.delete", approved=False).status, "rejected")
        self.assertEqual(reg.execute("file.delete", approved=True).status, "ok")

        reg.revoke_permission("workspace.read")
        self.assertEqual(reg.execute("file.read").status, "rejected")


if __name__ == "__main__":
    unittest.main()
