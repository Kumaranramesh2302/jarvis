import concurrent.futures
import unittest
from jarvis.commercial.byok import BYOKVault
from jarvis.commercial.plans import UsageMeter
from jarvis.backend.supabase_client import EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF


class TestStage128SecurityAndIntegration(unittest.TestCase):
    def test_byok_tamper_detection_and_isolation(self):
        vault = BYOKVault(master_secret="stage128-secret")
        rec = vault.set_key("tenant_1", "groq", "gsk_1234567890")
        self.assertEqual(vault.resolve_key_backend_only("tenant_1", "groq"), "gsk_1234567890")
        self.assertIsNone(vault.resolve_key_backend_only("tenant_2", "groq"))

        # Simulate storage tampering
        rec.mac_tag = "00" * 32
        with self.assertRaises(ValueError):
            vault.resolve_key_backend_only("tenant_1", "groq")

    def test_concurrent_usage_metering_and_error_accounting(self):
        meter = UsageMeter()
        meter.set_plan("u1", "personal")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: meter.record_request("u1", tokens=5), range(25)))
        err_count = meter.record_error("u1")
        self.assertEqual(err_count, 1)
        summary = meter.record_request("u1", tokens=5)
        self.assertEqual(summary["requests_used"], 26)
        self.assertEqual(summary["tokens_used"], 130)

    def test_qsimutron_isolation_preserved(self):
        self.assertEqual(EXPECTED_JARVIS_REF, "yoceiahrvhazzrmytcwy")
        self.assertEqual(FORBIDDEN_QSIMUTRON_REF, "eprgqndgxuycxqnbfznb")


if __name__ == "__main__":
    unittest.main()
