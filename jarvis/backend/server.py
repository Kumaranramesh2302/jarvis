"""Production HTTP REST API server for JARVIS."""

from __future__ import annotations

import asyncio
import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

from jarvis.automation.notifications import WindowsBalloonNotifier
from jarvis.automation.scheduler import PersistentScheduler
from jarvis.backend.auth_store import AuthError, AuthStore
from jarvis.backend.supabase_client import SupabaseClient
from jarvis.core.config import JarvisConfig
from jarvis.core.intelligence_hub.hub import UnifiedIntelligenceHub
from jarvis.diagnostics.doctor import run_doctor
from jarvis.personal_intelligence.task_manager import TaskManager


class JarvisAppState:
    """Shared backend application state with lazy-loaded optional subsystems."""

    def __init__(
        self,
        config: Optional[JarvisConfig] = None,
        data_dir: Path | str = "data",
    ) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config = config or JarvisConfig.from_env()
        self.auth = AuthStore(self.data_dir / "jarvis_auth.db")
        self.hub = UnifiedIntelligenceHub.create_default(self.config)
        self._scheduler: Optional[PersistentScheduler] = None
        self._tasks: Optional[TaskManager] = None
        self._supabase: Optional[SupabaseClient] = None

    @property
    def scheduler(self) -> PersistentScheduler:
        if self._scheduler is None:
            self._scheduler = PersistentScheduler(
                db_path=self.data_dir / "jarvis_reminders.db",
                notifier=WindowsBalloonNotifier(),
            )
        return self._scheduler

    @property
    def tasks(self) -> TaskManager:
        if self._tasks is None:
            self._tasks = TaskManager(db_path=self.data_dir / "jarvis_personal.db")
        return self._tasks

    @property
    def supabase(self) -> SupabaseClient:
        if self._supabase is None:
            self._supabase = SupabaseClient()
        return self._supabase


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    state: Optional[JarvisAppState] = None,
) -> ThreadingHTTPServer:
    app_state = state or JarvisAppState()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, payload: Dict[str, Any], req_id: str) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Request-ID", req_id)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            return json.loads(raw)

        def _require_auth(self, req_id: str) -> Optional[str]:
            auth_hdr = self.headers.get("Authorization", "")
            token = auth_hdr.removeprefix("Bearer ").strip()
            user = app_state.auth.verify_token(token)
            if user is None:
                self._send_json(401, {"error": "Unauthorized"}, req_id)
                return None
            return user

        def do_GET(self) -> None:  # noqa: N802
            req_id = uuid.uuid4().hex[:12]
            if self.path == "/companion":
                comp_path = Path(__file__).resolve().parent.parent / "web" / "companion.html"
                if comp_path.is_file():
                    body = comp_path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
            if self.path in ("/", "/app"):
                html_path = Path(__file__).resolve().parent.parent / "web" / "app.html"
                if html_path.is_file():
                    body = html_path.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
            if self.path == "/api/v1/health":
                self._send_json(200, {"status": "ok"}, req_id)
                return
            if self.path == "/api/v1/ready":
                doc = run_doctor(offline=True)
                code = 200 if doc["overall_status"] == "PASS" else 503
                self._send_json(code, doc, req_id)
                return
            if self.path == "/api/v1/system/status":
                if not self._require_auth(req_id):
                    return
                self._send_json(
                    200,
                    {
                        "provider": app_state.hub.brain.provider_name,
                        "supabase_configured": app_state.supabase.is_configured,
                    },
                    req_id,
                )
                return
            if self.path == "/api/v1/auth/me":
                user = self._require_auth(req_id)
                if not user:
                    return
                self._send_json(200, {"username": user}, req_id)
                return
            if self.path == "/api/v1/tasks":
                if not self._require_auth(req_id):
                    return
                tasks = [
                    {"id": t.id, "title": t.title, "project": t.project, "status": t.status.value}
                    for t in app_state.tasks.list_tasks()
                ]
                self._send_json(200, {"tasks": tasks}, req_id)
                return
            if self.path == "/api/v1/reminders":
                if not self._require_auth(req_id):
                    return
                rems = [
                    {"id": r.id, "message": r.message, "due_at": r.due_at.isoformat(), "status": r.status.value}
                    for r in app_state.scheduler.list_reminders()
                ]
                self._send_json(200, {"reminders": rems}, req_id)
                return
            self._send_json(404, {"error": "Not found"}, req_id)

        def do_POST(self) -> None:  # noqa: N802
            req_id = uuid.uuid4().hex[:12]
            try:
                data = self._read_json()
            except json.JSONDecodeError:
                self._send_json(400, {"error": "Invalid JSON"}, req_id)
                return

            if self.path == "/api/v1/auth/register":
                try:
                    app_state.auth.register(str(data.get("username", "")), str(data.get("password", "")))
                    self._send_json(201, {"status": "registered"}, req_id)
                except AuthError as exc:
                    self._send_json(400, {"error": str(exc)}, req_id)
                return

            if self.path == "/api/v1/auth/login":
                try:
                    tok = app_state.auth.login(str(data.get("username", "")), str(data.get("password", "")))
                    self._send_json(200, {"token": tok}, req_id)
                except AuthError as exc:
                    self._send_json(401, {"error": str(exc)}, req_id)
                return

            if self.path == "/api/v1/auth/logout":
                auth_hdr = self.headers.get("Authorization", "")
                token = auth_hdr.removeprefix("Bearer ").strip()
                app_state.auth.logout(token)
                self._send_json(200, {"status": "logged_out"}, req_id)
                return

            if self.path == "/api/v1/tasks":
                if not self._require_auth(req_id):
                    return
                t = app_state.tasks.create_task(
                    title=str(data.get("title", "")),
                    project=data.get("project"),
                )
                self._send_json(201, {"id": t.id, "title": t.title, "status": t.status.value}, req_id)
                return

            if self.path == "/api/v1/chat":
                if not self._require_auth(req_id):
                    return
                msg = str(data.get("message", "")).strip()
                reply = asyncio.run(app_state.hub.brain.respond(msg))
                self._send_json(
                    200,
                    {
                        "reply": reply.text,
                        "language": reply.analysis.response_language,
                        "provider": reply.provider_name,
                    },
                    req_id,
                )
                return

            self._send_json(404, {"error": "Not found"}, req_id)

    return ThreadingHTTPServer((host, port), Handler)
