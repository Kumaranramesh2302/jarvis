"""System health and diagnostics for JARVIS (Stage 7)."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from typing import List

from jarvis.core.config import ConfigError, JarvisConfig


@dataclass(frozen=True)
class DiagnosticCheck:
    name: str
    status: str  # "ok" | "warn" | "fail"
    detail: str


def run_diagnostics() -> List[DiagnosticCheck]:
    """Run non-destructive health checks across all JARVIS subsystems."""
    checks: List[DiagnosticCheck] = []

    py_ver = sys.version.split()[0]
    checks.append(
        DiagnosticCheck(
            name="python_runtime",
            status="ok" if sys.version_info >= (3, 11) else "warn",
            detail=f"Python {py_ver}",
        )
    )

    try:
        cfg = JarvisConfig.from_env()
        checks.append(
            DiagnosticCheck(
                name="configuration",
                status="ok",
                detail=f"provider={cfg.provider_type}, language={cfg.default_language}",
            )
        )
    except ConfigError as exc:
        checks.append(
            DiagnosticCheck(name="configuration", status="fail", detail=str(exc))
        )

    for pkg in ("sounddevice", "faster_whisper", "openwakeword"):
        installed = importlib.util.find_spec(pkg) is not None
        checks.append(
            DiagnosticCheck(
                name=f"optional_voice:{pkg}",
                status="ok" if installed else "warn",
                detail="installed" if installed else "not installed (fallback active)",
            )
        )

    return checks


def format_diagnostics(checks: List[DiagnosticCheck]) -> str:
    lines = ["JARVIS System Diagnostics:"]
    for c in checks:
        lines.append(f"  [{c.status.upper():4s}] {c.name}: {c.detail}")
    return "\n".join(lines)
