"""Stage 145: Full Autonomous Developer Loop, Enhanced ChatGPT Handoff, and Restart Recovery."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from jarvis.autonomous.stage141_orchestrator import PersistentDevQueue
from jarvis.autonomous.stage143_engine import (
    AutonomousEngineeringEngine,
    EngineeringReport,
)
from jarvis.autonomous.stage144_bridge import AntigravityIDEAdapter


def export_rich_handoff(
    handoff_dir: Path,
    *,
    task_description: str,
    project_context: Dict[str, Any],
    report: EngineeringReport,
    unresolved_issues: Optional[List[str]] = None,
    next_action_requested: str = "Review diff and provide next task.",
) -> Path:
    """Export a structured ChatGPT handoff JSON package without requiring any API key."""
    handoff_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = handoff_dir / f"stage145_handoff_{ts}.json"
    payload = {
        "task_description": task_description,
        "project_context": project_context,
        "changed_files": report.changed_files,
        "unified_diffs": report.diffs,
        "test_results": {
            "tests_ran": report.tests_ran,
            "passed": report.passed,
            "debug_attempts": report.debug_attempts,
        },
        "unresolved_issues": unresolved_issues or [],
        "next_action_requested": next_action_requested,
        "web_session_access": False,
        "simulated_external_response": False,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def parse_handoff_response(raw_json: str) -> Dict[str, Any]:
    """Parse a (simulated or external) ChatGPT JSON response into a safe next task."""
    data = json.loads(raw_json)
    next_obj = str(data.get("next_objective", "")).strip()
    if not next_obj:
        raise ValueError("Handoff response missing 'next_objective'.")
    return {
        "next_objective": next_obj,
        "approved": bool(data.get("approved", False)),
        "source": str(data.get("source", "simulated_chatgpt")),
    }


class Stage145FullLoop:
    """Coordinates Stage 143 engine, Stage 141 queue, and Stage 144 adapters."""

    def __init__(self, workspace: Path, db_path: str, handoff_dir: Path) -> None:
        self.workspace = workspace.resolve()
        self.queue = PersistentDevQueue(db_path)
        self.engine = AutonomousEngineeringEngine(self.workspace, max_debug_retries=2)
        self.antigravity = AntigravityIDEAdapter(self.workspace)
        self.handoff_dir = handoff_dir

    def antigravity_connection_status(self) -> str:
        hc = self.antigravity.health_check()
        return "CONNECTED" if hc.connected else "BLOCKED"

    def resume_from_restart(self) -> int:
        return self.queue.recover_in_progress()
