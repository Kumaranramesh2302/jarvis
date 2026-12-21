"""Stage 144: Modular Antigravity IDE Adapter & ChatGPT Handoff Architecture."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class AntigravityStatus:
    connected: bool
    status: str  # "READY" | "BLOCKED"
    ide_executable: Optional[str]
    cli_executable: Optional[str]
    reason: str


class AntigravityIDEAdapter:
    """Honest adapter for the installed Antigravity IDE."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        exe = local_app / "Programs" / "antigravity" / "Antigravity.exe"
        self.ide_executable = str(exe) if exe.is_file() else None
        self.cli_executable = shutil.which("agy")

    def health_check(self) -> AntigravityStatus:
        if self.cli_executable:
            return AntigravityStatus(
                connected=True,
                status="READY",
                ide_executable=self.ide_executable,
                cli_executable=self.cli_executable,
                reason="Supported agy CLI found in PATH.",
            )
        return AntigravityStatus(
            connected=False,
            status="BLOCKED",
            ide_executable=self.ide_executable,
            cli_executable=None,
            reason=(
                "Antigravity.exe is installed as a GUI Electron app, but no supported "
                "headless CLI ('agy') or programmatic task-submission API is available."
            ),
        )

    def submit_task(self, brief: str) -> Dict[str, Any]:
        hc = self.health_check()
        return {
            "execution_mode": "antigravity_ide",
            "status": hc.status,
            "submitted": False,
            "reason": hc.reason,
            "brief_preview": brief[:120],
        }

    def observe_state(self, task_id: str) -> Dict[str, Any]:
        return {"task_id": task_id, "status": "BLOCKED", "reason": self.health_check().reason}

    def retrieve_report(self, task_id: str) -> Dict[str, Any]:
        return {"task_id": task_id, "status": "BLOCKED", "report": None}


@dataclass
class ChatGPTHandoffAdapter:
    """Structured local prompt/report handoff adapter (no unauthorized web-session scraping)."""

    handoff_dir: Path

    def export_handoff_package(
        self,
        objective: str,
        report: Dict[str, Any],
    ) -> Path:
        self.handoff_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_path = self.handoff_dir / f"handoff_{ts}.json"
        payload = {
            "objective": objective,
            "report": report,
            "web_session_access": False,
            "note": "Copy/paste or send via authorized OpenAI API if JARVIS_CLOUD_API_KEY is configured.",
        }
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out_path
