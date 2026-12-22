"""Stage 4 Backend & Database Engineering tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from jarvis.backend.auth_store import AuthError, AuthStore
from jarvis.backend.production_config import ProductionConfig, get_security_headers
from jarvis.backend.rls_verifier import verify_rls_in_migration, verify_supabase_identity
from jarvis.backend.supabase_client import (
    EXPECTED_JARVIS_REF,
    FORBIDDEN_QSIMUTRON_REF,
    SupabaseClient,
    SupabaseIsolationError,
)


class TestStage4BackendAndDB(unittest.TestCase):
    def test_supabase_isolation_blocks_qsimutron_and_wrong_ref(self) -> None:
        with self.assertRaises(SupabaseIsolationError):
            SupabaseClient(url=f"https://{FORBIDDEN_QSIMUTRON_REF}.supabase.co", anon_key="k")
        with self.assertRaises(SupabaseIsolationError):
            SupabaseClient(url="https://wrongproject.supabase.co", anon_key="k")
        client = SupabaseClient(url=f"https://{EXPECTED_JARVIS_REF}.supabase.co", anon_key="k")
        self.assertTrue(client.is_configured)
        self.assertEqual(
            verify_supabase_identity(f"https://{EXPECTED_JARVIS_REF}.supabase.co"),
            EXPECTED_JARVIS_REF,
        )

    def test_supabase_health_check_retry_and_no_secret_leak(self) -> None:
        client = SupabaseClient(
            url=f"https://{EXPECTED_JARVIS_REF}.supabase.co",
            anon_key="super-secret-anon-key",
            timeout_sec=1.0,
            max_retries=1,
        )
        ok_resp = MagicMock()
        ok_resp.status = 200
        ok_resp.__enter__.return_value = ok_resp
        ok_resp.__exit__.return_value = False

        with patch("urllib.request.urlopen", side_effect=[TimeoutError("boom"), ok_resp]):
            result = client.health_check()
        self.assertTrue(result["ok"])
        self.assertEqual(result["status_code"], 200)
        self.assertNotIn("super-secret-anon-key", str(result))

    def test_supabase_health_check_unconfigured(self) -> None:
        with patch.dict("os.environ", {"JARVIS_SUPABASE_URL": "", "JARVIS_SUPABASE_ANON_KEY": ""}, clear=False):
            client = SupabaseClient(url="", anon_key="")
            result = client.health_check()
        self.assertFalse(result["ok"])
        self.assertFalse(result["configured"])

    def test_migration_001_and_002_rls_and_additive_safety(self) -> None:
        root = Path(__file__).resolve().parent.parent / "supabase" / "migrations"
        m1 = root / "001_jarvis_initial_schema.sql"
        m2 = root / "002_jarvis_indexes_and_rls_hardening.sql"
        self.assertEqual(verify_rls_in_migration(m1), [])

        sql2 = m2.read_text(encoding="utf-8").upper()
        self.assertIn("ALTER TABLE USERS ENABLE ROW LEVEL SECURITY", sql2)
        self.assertIn("ALTER TABLE AUDIT_LOGS ENABLE ROW LEVEL SECURITY", sql2)
        self.assertIn("CREATE INDEX IF NOT EXISTS", sql2)
        for forbidden in ("DROP TABLE", "TRUNCATE ", "DELETE FROM"):
            self.assertNotIn(forbidden, sql2)

    def test_production_config_and_security_headers(self) -> None:
        cfg = ProductionConfig()
        cfg.validate()
        headers = get_security_headers()
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["X-Frame-Options"], "DENY")

    def test_auth_store_register_login_verify_and_lockout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = AuthStore(Path(tmp) / "auth.db")
            store.register("kumaran", "secret123")
            token = store.login("kumaran", "secret123")
            self.assertEqual(store.verify_token(token), "kumaran")
            self.assertIsNone(store.verify_token("invalid-token"))
            for _ in range(5):
                with self.assertRaises(AuthError):
                    store.login("kumaran", "wrong")
            with self.assertRaises(AuthError):
                store.login("kumaran", "secret123")


if __name__ == "__main__":
    unittest.main()
