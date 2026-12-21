"""Phase 2 Backend, Auth, Tasks & Supabase Isolation tests."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from jarvis.backend.server import JarvisAppState, create_server
from jarvis.backend.supabase_client import SupabaseClient, SupabaseIsolationError
from jarvis.core.config import JarvisConfig


class TestPhase2Backend(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        cfg = JarvisConfig(provider_type="mock", memory_db_path=str(tmp_path / "mem.db"))
        state = JarvisAppState(config=cfg, data_dir=tmp_path)
        self.server = create_server(host="127.0.0.1", port=0, state=state)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def _req(self, path: str, method: str = "GET", body: dict | None = None, token: str | None = None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_qsimutron_isolation_guard(self) -> None:
        with self.assertRaises(SupabaseIsolationError):
            SupabaseClient(url="https://eprgqndgxuycxqnbfznb.supabase.co", anon_key="x")

    def test_auth_me_logout_and_tasks(self) -> None:
        self._req("/api/v1/auth/register", "POST", {"username": "alice", "password": "password123"})
        _, login_res = self._req("/api/v1/auth/login", "POST", {"username": "alice", "password": "password123"})
        tok = login_res["token"]

        st_me, me = self._req("/api/v1/auth/me", token=tok)
        self.assertEqual(st_me, 200)
        self.assertEqual(me["username"], "alice")

        st_t, created = self._req("/api/v1/tasks", "POST", {"title": "Verify RLS", "project": "JARVIS"}, token=tok)
        self.assertEqual(st_t, 201)
        self.assertEqual(created["title"], "Verify RLS")

        _, tasks_res = self._req("/api/v1/tasks", token=tok)
        self.assertEqual(len(tasks_res["tasks"]), 1)

        self._req("/api/v1/auth/logout", "POST", {}, token=tok)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._req("/api/v1/auth/me", token=tok)
        self.assertEqual(ctx.exception.code, 401)
