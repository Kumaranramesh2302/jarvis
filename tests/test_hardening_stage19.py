"""Automated tests for Stage 19: Hardening, Backup/Restore & Security."""

import tempfile
import unittest
from pathlib import Path

from jarvis.core.backup import backup_databases, restore_database, verify_sqlite_integrity
from jarvis.memory.storage import SQLiteMemoryStorage
from jarvis.memory.models import MemoryCategory, MemoryRecord


class TestHardeningStage19(unittest.TestCase):
    def test_backup_and_restore_preserves_integrity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data_dir = tmp_path / "data"
            backup_dir = tmp_path / "backup"
            db_file = data_dir / "jarvis_memory.db"

            store = SQLiteMemoryStorage(db_file)
            store.insert_memory(MemoryRecord(None, MemoryCategory.USER_PREFERENCE, "Use Tanglish"))

            backed = backup_databases(data_dir, backup_dir)
            self.assertEqual(len(backed), 1)
            self.assertTrue(verify_sqlite_integrity(backed[0]))

            db_file.unlink()
            self.assertTrue(restore_database(backed[0], db_file))
            self.assertTrue(verify_sqlite_integrity(db_file))
