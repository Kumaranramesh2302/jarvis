"""SQLite-backed Persistent Task Manager for JARVIS (Stage 12)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterator, List, Optional


class PersonalTaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    WAITING = "waiting"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class PersonalTask:
    id: int
    title: str
    project: Optional[str]
    priority: int  # 1 (highest) to 5 (lowest)
    due_at: Optional[datetime]
    depends_on: List[int]
    status: PersonalTaskStatus


class TaskManager:
    """Manages persistent tasks, project associations, and dependencies."""

    def __init__(self, db_path: str | Path = "data/jarvis_personal.db") -> None:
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
                CREATE TABLE IF NOT EXISTS personal_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    project TEXT,
                    priority INTEGER NOT NULL DEFAULT 3,
                    due_at TEXT,
                    depends_on TEXT NOT NULL DEFAULT '[]',
                    status TEXT NOT NULL DEFAULT 'pending'
                )
                """
            )

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> PersonalTask:
        return PersonalTask(
            id=int(row["id"]),
            title=str(row["title"]),
            project=row["project"],
            priority=int(row["priority"]),
            due_at=(
                datetime.fromisoformat(str(row["due_at"])) if row["due_at"] else None
            ),
            depends_on=[int(x) for x in json.loads(str(row["depends_on"]))],
            status=PersonalTaskStatus(str(row["status"])),
        )

    def create_task(
        self,
        title: str,
        project: Optional[str] = None,
        priority: int = 3,
        due_at: Optional[datetime] = None,
        depends_on: Optional[List[int]] = None,
    ) -> PersonalTask:
        if not title.strip():
            raise ValueError("Task title cannot be empty.")
        due_iso = (
            (due_at if due_at.tzinfo else due_at.astimezone()).isoformat()
            if due_at
            else None
        )
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO personal_tasks (title, project, priority, due_at, depends_on, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (
                    title.strip(),
                    project,
                    priority,
                    due_iso,
                    json.dumps(depends_on or []),
                ),
            )
            tid = int(cur.lastrowid)
        return self.get_task(tid)  # type: ignore[return-value]

    def get_task(self, task_id: int) -> Optional[PersonalTask]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM personal_tasks WHERE id = ?", (task_id,)
            ).fetchone()
            return self._row_to_task(row) if row else None

    def list_tasks(
        self,
        project: Optional[str] = None,
        status: Optional[PersonalTaskStatus] = None,
    ) -> List[PersonalTask]:
        clauses: List[str] = []
        params: List[object] = []
        if project is not None:
            clauses.append("LOWER(project) = LOWER(?)")
            params.append(project)
        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM personal_tasks {where} ORDER BY priority ASC, id ASC",
                tuple(params),
            ).fetchall()
            return [self._row_to_task(r) for r in rows]

    def can_start(self, task_id: int) -> bool:
        task = self.get_task(task_id)
        if task is None:
            return False
        for dep_id in task.depends_on:
            dep = self.get_task(dep_id)
            if dep is None or dep.status != PersonalTaskStatus.COMPLETED:
                return False
        return True

    def set_status(self, task_id: int, status: PersonalTaskStatus) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE personal_tasks SET status = ? WHERE id = ?",
                (status.value, task_id),
            )
            return cur.rowcount > 0

    def get_overdue_tasks(self, now: Optional[datetime] = None) -> List[PersonalTask]:
        ref = now or datetime.now().astimezone()
        overdue: List[PersonalTask] = []
        for t in self.list_tasks(status=PersonalTaskStatus.PENDING):
            if t.due_at is not None and t.due_at < ref:
                overdue.append(t)
        return overdue
