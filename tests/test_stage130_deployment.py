import unittest
from jarvis.backend.production_config import ProductionConfig, get_security_headers, load_production_config_from_env
from jarvis.backend.supabase_client import FORBIDDEN_QSIMUTRON_REF


class TestStage130Deployment(unittest.TestCase):
    def test_production_config_and_security_headers(self):
        cfg = load_production_config_from_env()
        self.assertGreater(cfg.rate_limit_per_minute, 0)
        headers = get_security_headers()
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    def test_qsimutron_ref_blocked_in_production_config(self):
        bad_cfg = ProductionConfig(supabase_project_ref=FORBIDDEN_QSIMUTRON_REF)
        with self.assertRaises(PermissionError):
            bad_cfg.validate()


if __name__ == "__main__":
    unittest.main()
