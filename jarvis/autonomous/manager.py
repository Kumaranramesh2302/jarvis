"""Stage 57: Long-Term Autonomous Execution & Recovery Manager."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import sqlite3
from typing import Any, Dict, List, Optional
import uuid


@dataclass
class AutonomousJob:
    job_id: str
    name: str
    status: str = "pending"  # pending, running, paused, completed, failed
    checkpoint: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    last_error: str = ""
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AutonomousExecutionManager:
    """SQLite-backed long-running autonomous job manager with checkpoints and safe recovery."""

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
                CREATE TABLE IF NOT EXISTS autonomous_jobs (
                    job_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    checkpoint_json TEXT NOT NULL,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    max_retries INTEGER NOT NULL DEFAULT 3,
                    last_error TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def create_job(self, name: str, max_retries: int = 3) -> AutonomousJob:
        job = AutonomousJob(job_id=f"job_{uuid.uuid4().hex[:8]}", name=name, max_retries=max_retries)
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO autonomous_jobs (job_id, name, status, checkpoint_json, retry_count, max_retries, last_error, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.job_id,
                    job.name,
                    job.status,
                    json.dumps(job.checkpoint),
                    job.retry_count,
                    job.max_retries,
                    job.last_error,
                    job.updated_at,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return job

    def save_checkpoint(self, job_id: str, checkpoint: Dict[str, Any], status: str = "running") -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE autonomous_jobs SET checkpoint_json = ?, status = ?, updated_at = ? WHERE job_id = ?",
                (json.dumps(checkpoint), status, now, job_id),
            )
            conn.commit()
        finally:
            conn.close()

    def record_failure(self, job_id: str, error: str) -> AutonomousJob:
        job = self.get_job(job_id)
        if not job:
            raise KeyError(f"Job not found: {job_id}")
        job.retry_count += 1
        job.last_error = error
        job.status = "paused" if job.retry_count < job.max_retries else "failed"
        job.updated_at = datetime.now(timezone.utc).isoformat()
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE autonomous_jobs SET retry_count = ?, last_error = ?, status = ?, updated_at = ? WHERE job_id = ?",
                (job.retry_count, job.last_error, job.status, job.updated_at, job.job_id),
            )
            conn.commit()
        finally:
            conn.close()
        return job

    def complete_job(self, job_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE autonomous_jobs SET status = 'completed', updated_at = ? WHERE job_id = ?",
                (now, job_id),
            )
            conn.commit()
        finally:
            conn.close()

    def get_job(self, job_id: str) -> Optional[AutonomousJob]:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM autonomous_jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not row:
                return None
            return AutonomousJob(
                job_id=row["job_id"],
                name=row["name"],
                status=row["status"],
                checkpoint=json.loads(row["checkpoint_json"]),
                retry_count=row["retry_count"],
                max_retries=row["max_retries"],
                last_error=row["last_error"],
                updated_at=row["updated_at"],
            )
        finally:
            conn.close()

    def list_recoverable_jobs(self) -> List[AutonomousJob]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM autonomous_jobs WHERE status IN ('pending', 'running', 'paused')"
            ).fetchall()
            return [
                AutonomousJob(
                    job_id=r["job_id"],
                    name=r["name"],
                    status=r["status"],
                    checkpoint=json.loads(r["checkpoint_json"]),
                    retry_count=r["retry_count"],
                    max_retries=r["max_retries"],
                    last_error=r["last_error"],
                    updated_at=r["updated_at"],
                )
                for r in rows
            ]
        finally:
            conn.close()
