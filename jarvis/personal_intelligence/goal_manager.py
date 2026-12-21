"""SQLite-backed Goal Management for JARVIS (Stage 12)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterator, List, Optional


class GoalStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


@dataclass(frozen=True)
class Goal:
    id: int
    title: str
    description: str
    priority: int
    status: GoalStatus
    milestones: List[str]
    completed_milestones: List[str]
    target_date: Optional[str]
    created_at: str
    updated_at: str

    @property
    def progress_percent(self) -> float:
        if self.status == GoalStatus.COMPLETED:
            return 100.0
        if not self.milestones:
            return 0.0
        return round((len(self.completed_milestones) / len(self.milestones)) * 100.0, 1)


class GoalManager:
    """Manages persistent user-approved goals and milestones."""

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
                CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    priority INTEGER NOT NULL DEFAULT 2,
                    status TEXT NOT NULL DEFAULT 'active',
                    milestones TEXT NOT NULL DEFAULT '[]',
                    completed_milestones TEXT NOT NULL DEFAULT '[]',
                    target_date TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _row_to_goal(row: sqlite3.Row) -> Goal:
        return Goal(
            id=int(row["id"]),
            title=str(row["title"]),
            description=str(row["description"]),
            priority=int(row["priority"]),
            status=GoalStatus(str(row["status"])),
            milestones=list(json.loads(str(row["milestones"]))),
            completed_milestones=list(json.loads(str(row["completed_milestones"]))),
            target_date=row["target_date"],
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def create_goal(
        self,
        title: str,
        description: str = "",
        priority: int = 2,
        target_date: Optional[str] = None,
    ) -> Goal:
        if not title.strip():
            raise ValueError("Goal title cannot be empty.")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO goals (title, description, priority, status, target_date, created_at, updated_at)
                VALUES (?, ?, ?, 'active', ?, ?, ?)
                """,
                (title.strip(), description.strip(), priority, target_date, now, now),
            )
            gid = int(cur.lastrowid)
        return self.get_goal(gid)  # type: ignore[return-value]

    def get_goal(self, goal_id: int) -> Optional[Goal]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM goals WHERE id = ?", (goal_id,)).fetchone()
            return self._row_to_goal(row) if row else None

    def list_goals(self, status: Optional[GoalStatus] = None) -> List[Goal]:
        sql = "SELECT * FROM goals"
        params: tuple[object, ...] = ()
        if status is not None:
            sql += " WHERE status = ?"
            params = (status.value,)
        sql += " ORDER BY priority ASC, id DESC"
        with self._connect() as conn:
            return [self._row_to_goal(r) for r in conn.execute(sql, params).fetchall()]

    def add_milestone(self, goal_id: int, milestone: str) -> bool:
        g = self.get_goal(goal_id)
        if g is None or not milestone.strip():
            return False
        ms = g.milestones + [milestone.strip()]
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE goals SET milestones = ?, updated_at = ? WHERE id = ?",
                (json.dumps(ms), now, goal_id),
            )
        return True

    def complete_milestone(self, goal_id: int, milestone: str) -> bool:
        g = self.get_goal(goal_id)
        if g is None or milestone not in g.milestones:
            return False
        done = list(g.completed_milestones)
        if milestone not in done:
            done.append(milestone)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE goals SET completed_milestones = ?, updated_at = ? WHERE id = ?",
                (json.dumps(done), now, goal_id),
            )
        return True

    def set_status(self, goal_id: int, status: GoalStatus) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE goals SET status = ?, updated_at = ? WHERE id = ?",
                (status.value, now, goal_id),
            )
            return cur.rowcount > 0

    def delete_goal(self, goal_id: int, *, confirmed: bool = False) -> bool:
        if not confirmed:
            raise PermissionError("Explicit confirmation required to delete a goal.")
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))
            return cur.rowcount > 0
