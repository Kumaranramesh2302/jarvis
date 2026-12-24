"""SQLite persistent storage with schema versioning and safe transactions."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, List, Optional

from jarvis.memory.models import MemoryCategory, MemoryRecord, PermissionStatus

SCHEMA_VERSION = 1

_SENSITIVE_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"eyJ[0-9A-Za-z_-]{20,}"),
    re.compile(r"\b(?:password|api[_\s-]?key|secret|oauth[_\s-]?token|bearer\s+[a-z0-9._-]+)\b\s*[:=]", re.IGNORECASE),
)


def is_sensitive_memory(content: str) -> bool:
    """Return True if text appears to contain secrets, API keys, tokens, or passwords."""
    text = content or ""
    return any(p.search(text) for p in _SENSITIVE_PATTERNS)


class MemoryStorageError(RuntimeError):
    """Raised when SQLite memory storage encounters a database error."""


class SQLiteMemoryStorage:
    """Lightweight local SQLite storage for JARVIS persistent memory."""

    def __init__(self, db_path: str | Path = "data/jarvis_memory.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @property
    def db_path(self) -> Path:
        return self._db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = sqlite3.connect(str(self._db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            with conn:
                yield conn
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Memory database error: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()

    def _init_schema(self) -> None:
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS schema_version (
                        version INTEGER PRIMARY KEY
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS memories (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT NOT NULL,
                        content TEXT NOT NULL,
                        project TEXT,
                        importance REAL NOT NULL DEFAULT 0.5,
                        permission_status TEXT NOT NULL DEFAULT 'explicit_approved',
                        language TEXT NOT NULL DEFAULT 'english',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    "INSERT OR IGNORE INTO schema_version (version) VALUES (?)",
                    (SCHEMA_VERSION,),
                )
        except sqlite3.DatabaseError as exc:
            raise MemoryStorageError(
                f"Memory database is corrupted or unreadable: {exc}"
            ) from exc

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> MemoryRecord:
        return MemoryRecord(
            id=int(row["id"]),
            category=MemoryCategory(row["category"]),
            content=str(row["content"]),
            project=row["project"],
            importance=float(row["importance"]),
            permission_status=PermissionStatus(row["permission_status"]),
            language=str(row["language"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def insert_memory(self, record: MemoryRecord) -> MemoryRecord:
        if not record.content or not record.content.strip():
            raise ValueError("Memory content cannot be empty.")
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    INSERT INTO memories
                    (category, content, project, importance, permission_status, language, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.category.value,
                        record.content.strip(),
                        record.project,
                        float(record.importance),
                        record.permission_status.value,
                        record.language,
                        record.created_at,
                        record.updated_at,
                    ),
                )
                new_id = cur.lastrowid
            return MemoryRecord(
                id=new_id,
                category=record.category,
                content=record.content.strip(),
                project=record.project,
                importance=record.importance,
                permission_status=record.permission_status,
                language=record.language,
                created_at=record.created_at,
                updated_at=record.updated_at,
            )
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Failed to insert memory: {exc}") from exc

    def get_memory(self, memory_id: int) -> Optional[MemoryRecord]:
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM memories WHERE id = ?", (memory_id,)
                ).fetchone()
                return self._row_to_record(row) if row else None
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Failed to read memory: {exc}") from exc

    def list_memories(
        self,
        category: Optional[MemoryCategory] = None,
        project: Optional[str] = None,
        limit: int = 50,
    ) -> List[MemoryRecord]:
        clauses: List[str] = []
        params: List[object] = []
        if category is not None:
            clauses.append("category = ?")
            params.append(category.value)
        if project is not None:
            clauses.append("LOWER(project) = LOWER(?)")
            params.append(project)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM memories {where_sql} ORDER BY updated_at DESC, id DESC LIMIT ?"
        params.append(limit)
        try:
            with self._connect() as conn:
                rows = conn.execute(sql, tuple(params)).fetchall()
                return [self._row_to_record(r) for r in rows]
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Failed to list memories: {exc}") from exc

    def update_memory(self, memory_id: int, new_content: str) -> bool:
        if not new_content or not new_content.strip():
            raise ValueError("Updated content cannot be empty.")
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    "UPDATE memories SET content = ?, updated_at = ? WHERE id = ?",
                    (new_content.strip(), now, memory_id),
                )
                return cur.rowcount > 0
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Failed to update memory: {exc}") from exc

    def delete_memory(self, memory_id: int) -> bool:
        try:
            with self._connect() as conn:
                cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
                return cur.rowcount > 0
        except sqlite3.Error as exc:
            raise MemoryStorageError(f"Failed to delete memory: {exc}") from exc
