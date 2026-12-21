"""SQLite-backed persistent workflow state and step checkpoints."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from jarvis.orchestration.workflow_models import (
    AuthorizationLevel,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)


class WorkflowStateStore:
    """Persists workflows and step checkpoints across application restarts."""

    def __init__(self, db_path: str | Path = "data/jarvis_workflows.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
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
                CREATE TABLE IF NOT EXISTS workflows (
                    workflow_id TEXT PRIMARY KEY,
                    objective TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    steps_json TEXT NOT NULL
                )
                """
            )

    def save(self, wf: Workflow) -> None:
        steps_data = [
            {
                "step_id": s.step_id,
                "title": s.title,
                "tool_name": s.tool_name,
                "params": s.params,
                "depends_on": s.depends_on,
                "auth_level": int(s.auth_level),
                "retryable": s.retryable,
                "idempotent": s.idempotent,
                "max_retries": s.max_retries,
                "attempts": s.attempts,
                "status": s.status,
                "output": s.output,
                "error": s.error,
            }
            for s in wf.steps
        ]
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO workflows (workflow_id, objective, status, created_at, steps_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    wf.workflow_id,
                    wf.objective,
                    wf.status.value,
                    wf.created_at,
                    json.dumps(steps_data, ensure_ascii=False),
                ),
            )

    def load(self, workflow_id: str) -> Optional[Workflow]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM workflows WHERE workflow_id = ?", (workflow_id,)
            ).fetchone()
            if row is None:
                return None
            raw_steps = json.loads(str(row["steps_json"]))
            steps = [
                WorkflowStep(
                    step_id=st["step_id"],
                    title=st["title"],
                    tool_name=st["tool_name"],
                    params=st.get("params", {}),
                    depends_on=st.get("depends_on", []),
                    auth_level=AuthorizationLevel(int(st.get("auth_level", 1))),
                    retryable=bool(st.get("retryable", False)),
                    idempotent=bool(st.get("idempotent", True)),
                    max_retries=int(st.get("max_retries", 0)),
                    attempts=int(st.get("attempts", 0)),
                    status=str(st.get("status", "pending")),
                    output=st.get("output"),
                    error=st.get("error"),
                )
                for st in raw_steps
            ]
            return Workflow(
                workflow_id=str(row["workflow_id"]),
                objective=str(row["objective"]),
                steps=steps,
                status=WorkflowStatus(str(row["status"])),
                created_at=str(row["created_at"]),
            )
