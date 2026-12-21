"""Safe SQLite backup and restore utilities for JARVIS (Stage 19)."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from typing import List


def verify_sqlite_integrity(db_path: Path) -> bool:
    if not db_path.is_file():
        return False
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        return bool(row and str(row[0]).lower() == "ok")
    finally:
        conn.close()


def backup_databases(data_dir: Path, backup_dir: Path) -> List[Path]:
    backup_dir.mkdir(parents=True, exist_ok=True)
    backed_up: List[Path] = []
    if not data_dir.is_dir():
        return backed_up
    for db in data_dir.glob("*.db"):
        if verify_sqlite_integrity(db):
            dst = backup_dir / db.name
            shutil.copy2(db, dst)
            backed_up.append(dst)
    return backed_up


def restore_database(backup_file: Path, target_db: Path) -> bool:
    if not verify_sqlite_integrity(backup_file):
        return False
    target_db.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backup_file, target_db)
    return verify_sqlite_integrity(target_db)
