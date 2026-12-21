"""SQLite-backed user authentication with PBKDF2-HMAC-SHA256 and brute-force lockout."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, Optional


class AuthError(RuntimeError):
    """Raised on authentication or registration failure."""


class AuthStore:
    """Manages user accounts, salted PBKDF2 password hashes, and session tokens."""

    def __init__(self, db_path: str | Path = "data/jarvis_auth.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._failed_attempts: Dict[str, int] = {}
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
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
        )
        return dk.hex()

    def register(self, username: str, password: str) -> None:
        uname = (username or "").strip().lower()
        if len(uname) < 3 or len(password) < 6:
            raise AuthError("Username (>=3 chars) and password (>=6 chars) required.")
        salt = secrets.token_hex(16)
        pw_hash = self._hash_password(password, salt)
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._connect() as conn:
                conn.execute(
                    "INSERT INTO users (username, salt, password_hash, created_at) VALUES (?, ?, ?, ?)",
                    (uname, salt, pw_hash, now),
                )
        except sqlite3.IntegrityError as exc:
            raise AuthError(f"User '{uname}' already exists.") from exc

    def login(self, username: str, password: str) -> str:
        uname = (username or "").strip().lower()
        if self._failed_attempts.get(uname, 0) >= 5:
            raise AuthError("Account temporarily locked due to failed attempts.")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT salt, password_hash FROM users WHERE username = ?", (uname,)
            ).fetchone()
        if row is None or not secrets.compare_digest(
            self._hash_password(password, str(row["salt"])), str(row["password_hash"])
        ):
            self._failed_attempts[uname] = self._failed_attempts.get(uname, 0) + 1
            raise AuthError("Invalid username or password.")

        self._failed_attempts[uname] = 0
        token = secrets.token_urlsafe(32)
        exp = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (token, username, expires_at) VALUES (?, ?, ?)",
                (token, uname, exp),
            )
        return token

    def verify_token(self, token: str) -> Optional[str]:
        if not token:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT username, expires_at FROM sessions WHERE token = ?", (token,)
            ).fetchone()
        if row is None:
            return None
        if datetime.now(timezone.utc) > datetime.fromisoformat(str(row["expires_at"])):
            return None
        return str(row["username"])

    def logout(self, token: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
