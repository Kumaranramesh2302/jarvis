"""Stage 130: Production Backend Configuration & Security Headers."""

from dataclasses import dataclass, field
import os
from typing import Dict, List
from jarvis.backend.supabase_client import EXPECTED_JARVIS_REF, FORBIDDEN_QSIMUTRON_REF


@dataclass
class ProductionConfig:
    host: str = "127.0.0.1"
    port: int = 8000
    allowed_origins: List[str] = field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:8000"])
    rate_limit_per_minute: int = 60
    request_timeout_sec: int = 30
    supabase_project_ref: str = EXPECTED_JARVIS_REF

    def validate(self) -> None:
        if self.supabase_project_ref == FORBIDDEN_QSIMUTRON_REF:
            raise PermissionError("Forbidden Q-Simutron project reference detected")
        if self.supabase_project_ref != EXPECTED_JARVIS_REF:
            raise ValueError(f"Unexpected Supabase project ref: {self.supabase_project_ref}")
        if self.rate_limit_per_minute <= 0:
            raise ValueError("rate_limit_per_minute must be positive")
        if self.request_timeout_sec <= 0:
            raise ValueError("request_timeout_sec must be positive")


def get_security_headers() -> Dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Cache-Control": "no-store",
    }


def load_production_config_from_env() -> ProductionConfig:
    origins_raw = os.environ.get("JARVIS_ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:8000")
    origins = [o.strip() for o in origins_raw.split(",") if o.strip()]
    cfg = ProductionConfig(
        host=os.environ.get("JARVIS_HOST", "127.0.0.1"),
        port=int(os.environ.get("JARVIS_PORT", "8000")),
        allowed_origins=origins,
        rate_limit_per_minute=int(os.environ.get("JARVIS_RATE_LIMIT", "60")),
        request_timeout_sec=int(os.environ.get("JARVIS_TIMEOUT_SEC", "30")),
        supabase_project_ref=os.environ.get("JARVIS_SUPABASE_REF", EXPECTED_JARVIS_REF),
    )
    cfg.validate()
    return cfg
