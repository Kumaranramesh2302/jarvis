"""Tests for Stage 41: Live DB, Auth & RLS Verification."""

import unittest
from pathlib import Path

from jarvis.backend.rls_verifier import verify_rls_in_migration, verify_supabase_identity
from jarvis.backend.supabase_client import SupabaseIsolationError

ROOT = Path(__file__).resolve().parent.parent


class TestStage41DBAuth(unittest.TestCase):
    def test_identity_verification_and_rls_policies(self) -> None:
        self.assertEqual(
            verify_supabase_identity("https://yoceiahrvhazzrmytcwy.supabase.co"),
            "yoceiahrvhazzrmytcwy",
        )
        with self.assertRaises(SupabaseIsolationError):
            verify_supabase_identity("https://eprgqndgxuycxqnbfznb.supabase.co")

        missing = verify_rls_in_migration(
            ROOT / "supabase" / "migrations" / "001_jarvis_initial_schema.sql"
        )
        self.assertEqual(missing, [])
