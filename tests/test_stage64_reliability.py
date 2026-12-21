import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from jarvis.core.backup import backup_databases, restore_database
from jarvis.backend.supabase_client import FORBIDDEN_QSIMUTRON_REF, EXPECTED_JARVIS_REF


class TestStage64Reliability(unittest.TestCase):
    def test_backup_and_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir) / "data"
            backup_dir = Path(tmpdir) / "backups"
            data_dir.mkdir(parents=True, exist_ok=True)
            db_file = data_dir / "jarvis_test.db"

            conn = sqlite3.connect(str(db_file))
            try:
                conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
                conn.execute("INSERT INTO items (name) VALUES ('verified_record')")
                conn.commit()
            finally:
                conn.close()

            backups = backup_databases(data_dir, backup_dir)
            self.assertEqual(len(backups), 1)

            restored_db = Path(tmpdir) / "restored.db"
            restore_database(backups[0], restored_db)
            conn2 = sqlite3.connect(str(restored_db))
            try:
                row = conn2.execute("SELECT name FROM items WHERE id = 1").fetchone()
                self.assertEqual(row[0], "verified_record")
            finally:
                conn2.close()

    def test_qsimutron_isolation_constants(self):
        self.assertEqual(FORBIDDEN_QSIMUTRON_REF, "eprgqndgxuycxqnbfznb")
        self.assertEqual(EXPECTED_JARVIS_REF, "yoceiahrvhazzrmytcwy")
        self.assertNotEqual(FORBIDDEN_QSIMUTRON_REF, EXPECTED_JARVIS_REF)


if __name__ == "__main__":
    unittest.main()
