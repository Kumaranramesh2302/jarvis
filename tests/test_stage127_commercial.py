import unittest
from jarvis.commercial.byok import BYOKVault
from jarvis.commercial.plans import UsageMeter


class TestStage127Commercial(unittest.TestCase):
    def test_byok_encryption_masking_and_tenant_isolation(self):
        vault = BYOKVault(master_secret="test-master-secret")
        rec = vault.set_key("user_a", "openai", "sk-secret-123456789", model="gpt-4o-mini")
        self.assertNotEqual(rec.encrypted_key, "sk-secret-123456789")
        self.assertEqual(rec.masked_key, "sk-***789")

        masked = vault.get_masked_status("user_a", "openai")
        self.assertEqual(masked["masked_key"], "sk-***789")
        self.assertIsNone(vault.get_masked_status("user_b", "openai"))

        self.assertEqual(vault.resolve_key_backend_only("user_a", "openai"), "sk-secret-123456789")
        self.assertTrue(vault.revoke_key("user_a", "openai"))
        self.assertIsNone(vault.resolve_key_backend_only("user_a", "openai"))

    def test_usage_metering_and_plan_rate_limit(self):
        meter = UsageMeter()
        meter.set_plan("user_free", "free")
        for _ in range(50):
            meter.record_request("user_free", tokens=10)
        with self.assertRaises(PermissionError):
            meter.record_request("user_free", tokens=10)

        meter.set_plan("user_pro", "pro")
        res = meter.record_request("user_pro", tokens=100)
        self.assertEqual(res["plan"], "pro")
        self.assertEqual(res["daily_limit"], 2000)


if __name__ == "__main__":
    unittest.main()
