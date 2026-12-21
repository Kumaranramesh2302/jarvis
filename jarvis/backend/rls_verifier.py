"""Stage 41: Supabase identity, migration SQL, and RLS verification."""

from __future__ import annotations

from pathlib import Path
from typing import List

from jarvis.backend.supabase_client import (
    EXPECTED_JARVIS_REF,
    FORBIDDEN_QSIMUTRON_REF,
    SupabaseIsolationError,
)


def verify_supabase_identity(url: str) -> str:
    """Verify URL targets JARVIS-PRODUCTION (yoceiahrvhazzrmytcwy) and never Q-Simutron."""
    cleaned = (url or "").strip()
    if FORBIDDEN_QSIMUTRON_REF in cleaned:
        raise SupabaseIsolationError("Forbidden Q-Simutron project reference detected.")
    if EXPECTED_JARVIS_REF not in cleaned:
        raise SupabaseIsolationError(
            f"Supabase URL does not match expected JARVIS ref '{EXPECTED_JARVIS_REF}'."
        )
    return EXPECTED_JARVIS_REF


def verify_rls_in_migration(sql_path: Path) -> List[str]:
    """Verify all user-owned tables in migration SQL have RLS enabled."""
    sql = sql_path.read_text(encoding="utf-8")
    required_tables = (
        "user_profiles",
        "devices",
        "device_sessions",
        "conversations",
        "messages",
        "memory_entries",
        "tasks",
        "reminders",
        "goals",
    )
    missing = [
        t for t in required_tables if f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY" not in sql
    ]
    return missing
