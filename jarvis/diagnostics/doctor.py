"""Unified health and diagnostics (--doctor) for JARVIS Stage 7."""

from __future__ import annotations

import importlib.util
import json
import platform
import sqlite3
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

from jarvis.automation.registry import ActionRegistry
from jarvis.core.config import ConfigError, JarvisConfig


@dataclass(frozen=True)
class DoctorCheck:
    category: str
    name: str
    status: str  # "PASS" | "WARN" | "FAIL" | "SKIPPED"
    detail: str
    remediation: str = ""


def _check_sqlite_db(name: str, db_path: Path) -> DoctorCheck:
    if not db_path.exists():
        return DoctorCheck(
            category="databases",
            name=name,
            status="PASS",
            detail=f"Not yet created ({db_path}); will initialize on first use.",
        )
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
            ok = row and str(row[0]).lower() == "ok"
            return DoctorCheck(
                category="databases",
                name=name,
                status="PASS" if ok else "FAIL",
                detail=f"integrity_check={row[0] if row else 'unknown'}",
                remediation="" if ok else "Backup and inspect the SQLite database.",
            )
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return DoctorCheck(
            category="databases",
            name=name,
            status="FAIL",
            detail=f"SQLite error: {exc}",
            remediation="Verify file permissions or restore from backup.",
        )


def run_doctor(offline: bool = False) -> Dict[str, Any]:
    """Run non-destructive diagnostics across all JARVIS subsystems."""
    checks: List[DoctorCheck] = []

    # 1. Core system
    py_ver = sys.version.split()[0]
    checks.append(
        DoctorCheck(
            category="core",
            name="python_version",
            status="PASS" if sys.version_info >= (3, 11) else "FAIL",
            detail=f"Python {py_ver} on {platform.system()} {platform.release()}",
            remediation="" if sys.version_info >= (3, 11) else "Install Python 3.11+.",
        )
    )

    try:
        cfg = JarvisConfig.from_env()
        checks.append(
            DoctorCheck(
                category="core",
                name="configuration",
                status="PASS",
                detail=f"provider={cfg.provider_type}, language={cfg.default_language}",
            )
        )
    except ConfigError as exc:
        cfg = JarvisConfig()
        checks.append(
            DoctorCheck(
                category="core",
                name="configuration",
                status="FAIL",
                detail=str(exc),
                remediation="Fix invalid environment variables in .env.",
            )
        )

    # 2. Databases (non-destructive)
    checks.append(_check_sqlite_db("memory_db", Path(cfg.memory_db_path)))
    checks.append(_check_sqlite_db("scheduler_db", Path("data/jarvis_reminders.db")))
    checks.append(_check_sqlite_db("knowledge_db", Path("data/jarvis_knowledge.db")))
    checks.append(_check_sqlite_db("personal_db", Path("data/jarvis_personal.db")))
    checks.append(_check_sqlite_db("workflow_db", Path("data/jarvis_workflows.db")))
    checks.append(_check_sqlite_db("adaptive_db", Path("data/jarvis_adaptive.db")))

    # 3. Providers
    if cfg.provider_type == "cloud" and not cfg.cloud_api_key:
        checks.append(
            DoctorCheck(
                category="providers",
                name="cloud_credentials",
                status="WARN",
                detail="Cloud provider selected but API key is not set.",
                remediation="Set JARVIS_CLOUD_API_KEY or switch to mock/local.",
            )
        )
    elif offline:
        checks.append(
            DoctorCheck(
                category="providers",
                name="network_connectivity",
                status="SKIPPED",
                detail="Skipped in --offline mode.",
            )
        )
    else:
        checks.append(
            DoctorCheck(
                category="providers",
                name="provider_config",
                status="PASS",
                detail=f"Configured provider '{cfg.provider_type}' is ready.",
            )
        )

    # 4. Optional Voice dependencies
    for pkg in ("sounddevice", "faster_whisper", "openwakeword"):
        installed = importlib.util.find_spec(pkg) is not None
        checks.append(
            DoctorCheck(
                category="voice",
                name=pkg,
                status="PASS" if installed else "WARN",
                detail="installed" if installed else "not installed (fallback active)",
                remediation="" if installed else f"Optional: pip install {pkg}",
            )
        )

    # 5. Automation, Plugins & GUI
    reg = ActionRegistry()
    checks.append(
        DoctorCheck(
            category="automation",
            name="action_registry",
            status="PASS",
            detail=f"{len(reg.list_actions())} whitelisted actions registered.",
        )
    )

    tk_ok = importlib.util.find_spec("tkinter") is not None
    checks.append(
        DoctorCheck(
            category="gui",
            name="tkinter",
            status="PASS" if tk_ok else "WARN",
            detail="available" if tk_ok else "not installed (CLI/voice fallback active)",
        )
    )

    ocr_ok = importlib.util.find_spec("pytesseract") is not None
    checks.append(
        DoctorCheck(
            category="multimodal",
            name="pytesseract",
            status="PASS" if ocr_ok else "WARN",
            detail="installed" if ocr_ok else "not installed (document/mock OCR active)",
        )
    )

    has_fail = any(c.status == "FAIL" for c in checks)
    overall = "FAIL" if has_fail else "PASS"
    return {
        "overall_status": overall,
        "offline_mode": offline,
        "checks": [asdict(c) for c in checks],
    }


def format_doctor_text(report: Dict[str, Any]) -> str:
    lines = [f"JARVIS Doctor Report (Overall: {report['overall_status']})"]
    for c in report["checks"]:
        lines.append(f"  [{c['status']:7s}] {c['category']}.{c['name']}: {c['detail']}")
        if c.get("remediation"):
            lines.append(f"            -> {c['remediation']}")
    return "\n".join(lines)


def format_doctor_json(report: Dict[str, Any]) -> str:
    return json.dumps(report, indent=2, ensure_ascii=False)
