"""SQLite-backed Experience & Feedback Store with secret redaction and project isolation."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

from jarvis.adaptive.feedback_models import ExperienceRecord, FeedbackRecord, OutcomeStatus
from jarvis.observability.logging_config import redact_sensitive


class ExperienceStore:
    """Stores approved feedback and workflow execution experiences."""

    def __init__(self, db_path: str | Path = "data/jarvis_adaptive.db") -> None:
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
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    sentiment TEXT NOT NULL,
                    language TEXT NOT NULL,
                    project TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS experiences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workflow_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    project TEXT,
                    error_category TEXT,
                    duration_ms REAL NOT NULL DEFAULT 0.0,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save_feedback(self, rec: FeedbackRecord) -> int:
        safe_text = redact_sensitive(rec.text)
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO feedback (text, sentiment, language, project, created_at) VALUES (?, ?, ?, ?, ?)",
                (safe_text, rec.sentiment, rec.language, rec.project, rec.created_at),
            )
            return int(cur.lastrowid)

    def list_feedback(self, project: Optional[str] = None) -> List[FeedbackRecord]:
        sql = "SELECT * FROM feedback"
        params: tuple[object, ...] = ()
        if project is not None:
            sql += " WHERE LOWER(project) = LOWER(?)"
            params = (project,)
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [
                FeedbackRecord(
                    id=int(r["id"]),
                    text=str(r["text"]),
                    sentiment=str(r["sentiment"]),
                    language=str(r["language"]),
                    project=r["project"],
                    created_at=str(r["created_at"]),
                )
                for r in rows
            ]

    def delete_feedback(self, feedback_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))
            return cur.rowcount > 0

    def save_experience(self, exp: ExperienceRecord) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO experiences (workflow_id, tool_name, outcome, project, error_category, duration_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exp.workflow_id,
                    exp.tool_name,
                    exp.outcome.value,
                    exp.project,
                    exp.error_category,
                    exp.duration_ms,
                    exp.created_at,
                ),
            )
            return int(cur.lastrowid)

    def list_experiences(self, project: Optional[str] = None) -> List[ExperienceRecord]:
        sql = "SELECT * FROM experiences"
        params: tuple[object, ...] = ()
        if project is not None:
            sql += " WHERE LOWER(project) = LOWER(?)"
            params = (project,)
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [
                ExperienceRecord(
                    id=int(r["id"]),
                    workflow_id=str(r["workflow_id"]),
                    tool_name=str(r["tool_name"]),
                    outcome=OutcomeStatus(str(r["outcome"])),
                    project=r["project"],
                    error_category=r["error_category"],
                    duration_ms=float(r["duration_ms"]),
                    created_at=str(r["created_at"]),
                )
                for r in rows
            ]
