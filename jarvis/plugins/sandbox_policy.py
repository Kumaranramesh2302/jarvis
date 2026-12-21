"""Sandbox policy and environment sanitization for subprocess plugin workers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class SandboxPolicy:
    """Resource limits and environment allowlist for isolated plugin workers."""

    startup_timeout: float = 5.0
    execution_timeout: float = 5.0
    shutdown_timeout: float = 2.0
    max_request_bytes: int = 65536
    max_response_bytes: int = 65536
    max_concurrent_workers: int = 4
    env_allowlist: Tuple[str, ...] = (
        "PATH",
        "SYSTEMROOT",
        "TEMP",
        "TMP",
        "PYTHONUTF8",
        "PYTHONPATH",
    )


def build_sanitized_env(policy: SandboxPolicy) -> Dict[str, str]:
    """Return a minimal environment dictionary containing only allowlisted keys."""
    sanitized: Dict[str, str] = {"PYTHONUTF8": "1"}
    for key in policy.env_allowlist:
        val = os.environ.get(key)
        if val is not None:
            sanitized[key] = val
    return sanitized
