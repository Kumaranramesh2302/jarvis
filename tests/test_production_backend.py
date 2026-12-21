"""Real HTTP integration & security tests for Production JARVIS Backend."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from jarvis.backend.server import JarvisAppState, create_server
from jarvis.core.config import JarvisConfig


class TestProductionBackend(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)
        cfg = JarvisConfig(
            provider_type="mock",
            memory_db_path=str(tmp_path / "mem.db"),
        )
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

    def test_health_auth_and_protected_chat(self) -> None:
        st, health = self._req("/api/v1/health")
        self.assertEqual(st, 200)
        self.assertEqual(health["status"], "ok")

        # Unauthenticated chat must return 401
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._req("/api/v1/chat", method="POST", body={"message": "hi"})
        self.assertEqual(ctx.exception.code, 401)

        # Register & login
        st_reg, _ = self._req("/api/v1/auth/register", method="POST", body={"username": "subi", "password": "secret123"})
        self.assertEqual(st_reg, 201)
        st_log, login_res = self._req("/api/v1/auth/login", method="POST", body={"username": "subi", "password": "secret123"})
        self.assertEqual(st_log, 200)
        token = login_res["token"]

        # Authenticated Tanglish chat
        st_chat, chat_res = self._req("/api/v1/chat", method="POST", body={"message": "Vanakkam Jarvis, epdi irukka?"}, token=token)
        self.assertEqual(st_chat, 200)
        self.assertEqual(chat_res["language"], "tanglish")
