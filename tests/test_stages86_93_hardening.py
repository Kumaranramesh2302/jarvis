import concurrent.futures
from pathlib import Path
import sqlite3
import tempfile
import unittest
from jarvis.os.controller import PersonalOSController
from jarvis.core.backup import backup_databases, restore_database
from jarvis.agents.bus import AgentCollaborationBus


class TestStages86To93Hardening(unittest.TestCase):
    def test_stage88_89_personal_os_offline_operation(self):
        os_ctrl = PersonalOSController()
        res = os_ctrl.handle_request("Intha project-la pending tasks enna?")
        self.assertEqual(res["language"], "tanglish")
        self.assertTrue(res["plan_valid"])

    def test_stage91_concurrent_stability(self):
        bus = AgentCollaborationBus()
        bus.register_agent("worker", lambda m: m.payload["n"] * 2)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            vals = list(pool.map(lambda n: bus.send("os", "worker", "calc", {"n": n}), range(15)))
        self.assertEqual(vals, [n * 2 for n in range(15)])

    def test_stage92_backup_and_restore_isolation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir) / "data"
            backup_dir = Path(tmpdir) / "backups"
            data_dir.mkdir(parents=True, exist_ok=True)
            db_file = data_dir / "stage92.db"
            conn = sqlite3.connect(str(db_file))
            try:
                conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
                conn.execute("INSERT INTO t (v) VALUES ('ok')")
                conn.commit()
            finally:
                conn.close()

            backups = backup_databases(data_dir, backup_dir)
            self.assertEqual(len(backups), 1)
            restored = Path(tmpdir) / "restored.db"
            restore_database(backups[0], restored)
            conn2 = sqlite3.connect(str(restored))
            try:
                self.assertEqual(conn2.execute("SELECT v FROM t WHERE id=1").fetchone()[0], "ok")
            finally:
                conn2.close()


if __name__ == "__main__":
    unittest.main()
