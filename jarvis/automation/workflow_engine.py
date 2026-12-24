"""Stage 15: Restart-safe multi-step workflow engine with approval checkpoints."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional

from jarvis.proactive.context_monitor import classify_action_level


@dataclass(frozen=True)
class WorkflowStep:
    step_id: str
    action: str
    payload: Dict[str, Any]


@dataclass(frozen=True)
class WorkflowRun:
    run_id: int
    workflow_name: str
    status: str  # "COMPLETED" | "AWAITING_APPROVAL" | "CANCELLED" | "FAILED"
    current_step: int
    pending_action: Optional[str]
    history: List[str]


class WorkflowEngine:
    """SQLite-persisted multi-step workflow executor enforcing Level 3 approval gates."""

    def __init__(self, db_path: str | Path = "data/jarvis_workflows.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Any]] = {}
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = sqlite3.connect(str(self._db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn
        finally:
            if conn is not None:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workflow_name TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_step INTEGER NOT NULL DEFAULT 0,
                    pending_action TEXT,
                    history_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL
                )
                """
            )

    def register_handler(self, action: str, handler: Callable[[Dict[str, Any]], Any]) -> None:
        self._handlers[action] = handler

    def _save_run(
        self,
        run_id: int,
        status: str,
        current_step: int,
        pending_action: Optional[str],
        history: List[str],
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE workflow_runs
                SET status = ?, current_step = ?, pending_action = ?, history_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, current_step, pending_action, json.dumps(history), now, run_id),
            )

    def start(self, workflow_name: str, steps: List[WorkflowStep]) -> WorkflowRun:
        now = datetime.now(timezone.utc).isoformat()
        steps_data = [{"step_id": s.step_id, "action": s.action, "payload": s.payload} for s in steps]
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO workflow_runs (workflow_name, steps_json, status, current_step, pending_action, history_json, updated_at)
                VALUES (?, ?, 'RUNNING', 0, NULL, '[]', ?)
                """,
                (workflow_name, json.dumps(steps_data), now),
            )
            run_id = int(cur.lastrowid)
        return self.resume(run_id, approved=False)

    def list_runs(self, limit: int = 20) -> List[WorkflowRun]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM workflow_runs ORDER BY id DESC LIMIT ?", (max(1, int(limit)),)
            ).fetchall()
        return [
            WorkflowRun(
                int(r["id"]),
                str(r["workflow_name"]),
                str(r["status"]),
                int(r["current_step"]),
                r["pending_action"],
                json.loads(str(r["history_json"])),
            )
            for r in rows
        ]

    def get_run(self, run_id: int) -> WorkflowRun:
        with self._connect() as conn:
            r = conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
        if r is None:
            raise KeyError(f"Workflow run {run_id} not found")
        return WorkflowRun(
            int(r["id"]),
            str(r["workflow_name"]),
            str(r["status"]),
            int(r["current_step"]),
            r["pending_action"],
            json.loads(str(r["history_json"])),
        )

    def reject(self, run_id: int) -> WorkflowRun:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(f"Workflow run {run_id} not found")
        if str(row["status"]) != "AWAITING_APPROVAL":
            raise ValueError(f"Workflow run {run_id} is not awaiting approval (status={row['status']})")
        history = json.loads(str(row["history_json"]))
        history.append(f"rejected:{row['pending_action']}")
        self._save_run(run_id, "CANCELLED", int(row["current_step"]), None, history)
        return WorkflowRun(run_id, str(row["workflow_name"]), "CANCELLED", int(row["current_step"]), None, history)

    def cancel(self, run_id: int) -> WorkflowRun:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(f"Workflow run {run_id} not found")
        history = json.loads(str(row["history_json"]))
        history.append("cancelled")
        self._save_run(run_id, "CANCELLED", int(row["current_step"]), None, history)
        return WorkflowRun(run_id, str(row["workflow_name"]), "CANCELLED", int(row["current_step"]), None, history)

    def resume(self, run_id: int, approved: bool = False) -> WorkflowRun:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(f"Workflow run {run_id} not found")
        if str(row["status"]) in ("COMPLETED", "CANCELLED"):
            return WorkflowRun(
                run_id,
                str(row["workflow_name"]),
                str(row["status"]),
                int(row["current_step"]),
                row["pending_action"],
                json.loads(str(row["history_json"])),
            )

        steps = json.loads(str(row["steps_json"]))
        idx = int(row["current_step"])
        history: List[str] = json.loads(str(row["history_json"]))
        name = str(row["workflow_name"])

        while idx < len(steps):
            step = steps[idx]
            action = str(step["action"])
            level = classify_action_level(action)
            if level == "LEVEL_3_APPROVAL_REQUIRED" and not approved:
                history.append(f"awaiting_approval:{step['step_id']}:{action}")
                self._save_run(run_id, "AWAITING_APPROVAL", idx, action, history)
                return WorkflowRun(run_id, name, "AWAITING_APPROVAL", idx, action, history)

            approved = False  # approval applies only to the single gated step
            handler = self._handlers.get(action)
            if handler is None:
                history.append(f"failed:{step['step_id']}:missing_handler")
                self._save_run(run_id, "FAILED", idx, None, history)
                return WorkflowRun(run_id, name, "FAILED", idx, None, history)
            try:
                handler(dict(step.get("payload", {})))
                history.append(f"done:{step['step_id']}:{action}")
                idx += 1
            except Exception as exc:
                history.append(f"failed:{step['step_id']}:{type(exc).__name__}")
                self._save_run(run_id, "FAILED", idx, None, history)
                return WorkflowRun(run_id, name, "FAILED", idx, None, history)

        self._save_run(run_id, "COMPLETED", idx, None, history)
        return WorkflowRun(run_id, name, "COMPLETED", idx, None, history)
