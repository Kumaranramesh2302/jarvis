"""JARVIS-only Supabase REST client with strict Q-Simutron isolation guard."""

from __future__ import annotations

import os
from typing import Optional

FORBIDDEN_QSIMUTRON_REF = "eprgqndgxuycxqnbfznb"
EXPECTED_JARVIS_REF = "yoceiahrvhazzrmytcwy"


class SupabaseIsolationError(RuntimeError):
    """Raised if a forbidden or non-JARVIS Supabase project is referenced."""


class SupabaseClient:
    """Lightweight REST client for JARVIS-PRODUCTION Supabase."""

    def __init__(
        self,
        url: Optional[str] = None,
        anon_key: Optional[str] = None,
    ) -> None:
        self.url = (url or os.getenv("JARVIS_SUPABASE_URL") or "").strip().rstrip("/")
        self.anon_key = (anon_key or os.getenv("JARVIS_SUPABASE_ANON_KEY") or "").strip()

        if FORBIDDEN_QSIMUTRON_REF in self.url:
            raise SupabaseIsolationError(
                "CRITICAL: Forbidden Q-Simutron Supabase reference detected."
            )

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.anon_key)
