"""Stage 141: Persistent Autonomous Developer Orchestrator with Live Instruction Provider & Supported Antigravity Boundary."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import sqlite3
import subprocess
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from jarvis.autonomous.dev_loop import AutonomousDevLoop, DevSessionResult
from jarvis.autonomous.manager import AutonomousExecutionManager
from jarvis.intelligence.provider import BaseProvider


@dataclass
class QueuedDevTask:
    task_id: str
    objective: str
    status: str = "pending"  # pending, in_progress, completed, failed
    report_json: str = "{}"
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class PersistentDevQueue:
    """SQLite-backed persistent development task queue with restart recovery."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dev_task_queue (
                    task_id TEXT PRIMARY KEY,
                    objective TEXT NOT NULL,
                    status TEXT NOT NULL,
                    report_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def enqueue(self, objective: str) -> QueuedDevTask:
        task = QueuedDevTask(task_id=f"devq_{uuid.uuid4().hex[:8]}", objective=objective)
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO dev_task_queue (task_id, objective, status, report_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (task.task_id, task.objective, task.status, task.report_json, task.created_at),
            )
            conn.commit()
        finally:
            conn.close()
        return task

    def recover_in_progress(self) -> int:
        """Reset interrupted in_progress tasks back to pending on restart."""
        conn = self._connect()
        try:
            cur = conn.execute(
                "UPDATE dev_task_queue SET status = 'pending' WHERE status = 'in_progress'"
            )
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()

    def dequeue_next(self) -> Optional[QueuedDevTask]:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM dev_task_queue WHERE status = 'pending' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE dev_task_queue SET status = 'in_progress' WHERE task_id = ?",
                (row["task_id"],),
            )
            conn.commit()
            return QueuedDevTask(
                task_id=row["task_id"],
                objective=row["objective"],
                status="in_progress",
                report_json=row["report_json"],
                created_at=row["created_at"],
            )
        finally:
            conn.close()

    def mark_done(self, task_id: str, status: str, report: Dict[str, Any]) -> None:
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE dev_task_queue SET status = ?, report_json = ? WHERE task_id = ?",
                (status, json.dumps(report), task_id),
            )
            conn.commit()
        finally:
            conn.close()


class AntigravityBridge:
    """Supported interface boundary to Antigravity CLI (`agy`) when installed."""

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace
        self.agy_path = shutil.which("agy")

    @property
    def is_available(self) -> bool:
        return self.agy_path is not None

    def submit_task(self, instruction: str) -> Dict[str, Any]:
        if not self.agy_path:
            return {
                "submitted": False,
                "mode": "unavailable",
                "reason": "Antigravity CLI ('agy') not found in PATH.",
            }
        proc = subprocess.run(
            [self.agy_path, "run", instruction],
            cwd=str(self.workspace),
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        return {
            "submitted": proc.returncode == 0,
            "mode": "agy_cli",
            "returncode": proc.returncode,
            "stdout": proc.stdout[-1000:],
            "stderr": proc.stderr[-500:],
        }


def parse_unittest_report(output: str) -> Dict[str, Any]:
    """Parse Python unittest output into structured verification metrics."""
    m = re.search(r"Ran\s+(\d+)\s+tests?\s+in\s+([\d.]+)s", output)
    count = int(m.group(1)) if m else 0
    duration = float(m.group(2)) if m else 0.0
    passed = "OK" in output and "FAILED" not in output and count > 0
    return {"tests_ran": count, "duration_s": duration, "passed": passed}


class Stage141Orchestrator:
    """Coordinates instruction provider, bounded dev loop, queue, and progress notifications."""

    def __init__(
        self,
        provider: BaseProvider,
        db_path: str,
        workspace: Path,
        *,
        session_budget_minutes: int = 25,
        max_iterations: int = 3,
        notify: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.provider = provider
        self.manager = AutonomousExecutionManager(db_path=db_path)
        self.queue = PersistentDevQueue(db_path=db_path)
        self.loop = AutonomousDevLoop(
            self.manager, session_budget_minutes=session_budget_minutes
        )
        self.workspace = workspace
        self.antigravity = AntigravityBridge(workspace)
        self.max_iterations = max(1, min(5, max_iterations))
        self.notify = notify or (lambda _msg: None)

    def git_checkpoint(self, label: str) -> Dict[str, Any]:
        if not shutil.which("git"):
            return {"ok": False, "reason": "git not installed in PATH"}
        proc = subprocess.run(
            ["git", "status", "--short"],
            cwd=str(self.workspace),
            capture_output=True,
            text=True,
            check=False,
        )
        return {"ok": proc.returncode == 0, "label": label, "status": proc.stdout.strip()}

    async def generate_instruction(self, objective: str) -> str:
        self.notify(f"[PLAN] Requesting instruction from {self.provider.name}...")
        resp = await self.provider.generate(
            [
                {
                    "role": "system",
                    "content": "You are JARVIS Autonomous Dev Planner. Output a concise 1-sentence implementation instruction.",
                },
                {"role": "user", "content": f"Objective: {objective}"},
            ],
            temperature=0.2,
        )
        return resp.content.strip()

    async def analyze_and_plan_next(self, result: DevSessionResult) -> str:
        self.notify(f"[AUDIT] Analyzing report via {self.provider.name}...")
        resp = await self.provider.generate(
            [
                {
                    "role": "system",
                    "content": "You are JARVIS Autonomous Dev Auditor. Based on the test result, suggest the next 1-sentence milestone.",
                },
                {
                    "role": "user",
                    "content": f"Objective: {result.objective} | Passed: {result.test_passed} | Notes: {result.audit_notes}",
                },
            ],
            temperature=0.2,
        )
        return resp.content.strip()
