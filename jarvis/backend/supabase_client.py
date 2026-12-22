"""JARVIS-only Supabase REST client with strict Q-Simutron isolation guard."""

from __future__ import annotations

import os
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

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
        timeout_sec: float = 5.0,
        max_retries: int = 1,
    ) -> None:
        self.url = (url or os.getenv("JARVIS_SUPABASE_URL") or "").strip().rstrip("/")
        self.anon_key = (anon_key or os.getenv("JARVIS_SUPABASE_ANON_KEY") or "").strip()
        self.timeout_sec = float(timeout_sec)
        self.max_retries = max(0, int(max_retries))

        if FORBIDDEN_QSIMUTRON_REF in self.url:
            raise SupabaseIsolationError(
                "CRITICAL: Forbidden Q-Simutron Supabase reference detected."
            )
        if self.url and EXPECTED_JARVIS_REF not in self.url:
            raise SupabaseIsolationError(
                f"Supabase URL must target dedicated JARVIS project '{EXPECTED_JARVIS_REF}'."
            )

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.anon_key)

    def _headers(self) -> Dict[str, str]:
        return {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {self.anon_key}",
            "Accept": "application/json",
        }

    def health_check(self) -> Dict[str, Any]:
        """Read-only Supabase GoTrue health check with bounded timeout and retry."""
        if not self.is_configured:
            return {"ok": False, "configured": False, "status_code": None, "error": "not_configured"}

        endpoint = f"{self.url}/auth/v1/health"
        last_error = "unknown_error"
        for _ in range(self.max_retries + 1):
            req = urllib.request.Request(endpoint, headers=self._headers(), method="GET")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    status = int(getattr(resp, "status", 200))
                    return {
                        "ok": 200 <= status < 300,
                        "configured": True,
                        "status_code": status,
                        "error": None,
                    }
            except urllib.error.HTTPError as exc:
                return {
                    "ok": False,
                    "configured": True,
                    "status_code": int(exc.code),
                    "error": f"http_{exc.code}",
                }
            except (urllib.error.URLError, TimeoutError, OSError):
                last_error = "network_error"

        return {"ok": False, "configured": True, "status_code": None, "error": last_error}
