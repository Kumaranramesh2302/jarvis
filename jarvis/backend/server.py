"""Production HTTP REST API server for JARVIS."""

from __future__ import annotations

import asyncio
import json
import threading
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
        self._file_search: Optional[Any] = None
        self._web_research: Optional[Any] = None
        self._workflows: Optional[Any] = None
        self._screen_vision: Optional[Any] = None
        self.voice_service: Optional[Any] = None
        self.voice_state_fn: Optional[Any] = None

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

    @property
    def file_search(self) -> Any:
        if self._file_search is None:
            from jarvis.knowledge.safe_file_search import SafeFileSearch
            # Never auto-authorize app data_dir; require explicit user-approved roots.
            self._file_search = SafeFileSearch([])
        return self._file_search

    @property
    def web_research(self) -> Any:
        if self._web_research is None:
            from jarvis.knowledge.web_research import WebResearchEngine
            self._web_research = WebResearchEngine(provider=None, online_enabled=False)
        return self._web_research

    @property
    def workflows(self) -> Any:
        if self._workflows is None:
            from jarvis.automation.workflow_engine import WorkflowEngine
            self._workflows = WorkflowEngine(db_path=self.data_dir / "jarvis_workflows.db")
        return self._workflows

    @property
    def screen_vision(self) -> Any:
        if self._screen_vision is None:
            from jarvis.vision.screen_vision import ScreenVisionEngine
            self._screen_vision = ScreenVisionEngine(
                permission_granted=False,
                permission_file=self.data_dir / "screen_permission.json",
            )
        return self._screen_vision

    def get_daily_briefing(self) -> str:
        from jarvis.personal_intelligence.daily_briefing import DailyBriefingGenerator
        from jarvis.personal_intelligence.goal_manager import GoalManager
        goals = GoalManager(db_path=self.data_dir / "jarvis_personal.db")
        return DailyBriefingGenerator(self.scheduler, self.tasks, goals).generate()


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
            if self.path in ("/", "/3d", "/home3d"):
                html_3d = Path(__file__).resolve().parent.parent / "web" / "home_3d.html"
                if html_3d.is_file():
                    body = html_3d.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(body)
                    return
            if self.path == "/api/v1/hub/snapshot":
                vs = app_state.voice_service
                try:
                    from jarvis.os.windows_control import WindowsControlAgent
                    sys_stats = WindowsControlAgent().get_system_stats()
                except Exception:
                    sys_stats = {}
                try:
                    from jarvis.integrations.google_oauth import GoogleOAuthAdapter
                    oa = GoogleOAuthAdapter().status()
                    oauth_info = {"authenticated": oa.authenticated, "configured": oa.configured, "reason": oa.reason}
                except Exception as exc:
                    oauth_info = {"authenticated": False, "configured": False, "reason": str(exc)}
                try:
                    doc = run_doctor(offline=True)
                    diag = {"overall_status": doc.get("overall_status"), "checks": doc.get("checks", [])}
                except Exception as exc:
                    diag = {"overall_status": "ERROR", "error": str(exc)}
                try:
                    tasks = [
                        {"id": t.id, "title": t.title, "status": t.status.value}
                        for t in app_state.tasks.list_tasks()[:10]
                    ]
                except Exception:
                    tasks = []
                try:
                    reminders = [
                        {"id": r.id, "message": r.message, "due_at": r.due_at.isoformat(), "status": r.status.value}
                        for r in app_state.scheduler.list_reminders()[:10]
                    ]
                except Exception:
                    reminders = []
                clap = getattr(vs, "clap_detector", None) if vs is not None else None
                self._send_json(
                    200,
                    {
                        "ai": {
                            "provider": app_state.hub.brain.provider_name,
                            "model": app_state.config.gemini_model,
                            "billing": "Free Tier ($0.00)",
                        },
                        "voice": {
                            "state": getattr(getattr(vs, "state", None), "value", "IDLE") if vs else "IDLE",
                            "muted": bool(getattr(vs, "muted", False)) if vs else False,
                            "clap_enabled": bool(clap.enabled) if clap else False,
                            "clap_sensitivity": round(float(clap.sensitivity), 2) if clap else 0.7,
                            "tts_worker_alive": bool(
                                vs is not None
                                and getattr(vs, "_sapi_worker", None) is not None
                                and vs._sapi_worker.poll() is None
                            ),
                            "last_timings": dict(getattr(vs, "last_timings", {})) if vs else {},
                            "last_error": getattr(vs, "last_error", None) if vs else None,
                        },
                        "database": {
                            "supabase_configured": app_state.supabase.is_configured,
                            "project_ref": "yoceiahrvhazzrmytcwy",
                            "migration_002": "Pending approval (not applied to live DB)",
                            "sqlite_memory": str(app_state.config.memory_db_path),
                        },
                        "integrations": {
                            "google_oauth": oauth_info,
                            "home_assistant": "Optional local adapter ready (no hardware configured)",
                            "remote_companion": "/companion",
                        },
                        "system": sys_stats,
                        "tasks": tasks,
                        "reminders": reminders,
                        "daily_briefing": (lambda: app_state.get_daily_briefing())(),
                        "research_status": "Offline (no live free search provider configured)",
                        "screen_intelligence": app_state.screen_vision.get_status(),
                        "permissions": {"application": True, "browser": True, "email_send": False, "destructive_actions": "approval_required"},
                        "diagnostics": diag,
                    },
                    req_id,
                )
                return
            if self.path == "/api/v1/voice/telemetry":
                vs = app_state.voice_service
                state_val = "IDLE"
                if app_state.voice_state_fn is not None:
                    try:
                        st = app_state.voice_state_fn()
                        state_val = getattr(st, "value", str(st))
                    except Exception:
                        state_val = "IDLE"
                elif vs is not None:
                    state_val = getattr(getattr(vs, "state", None), "value", "IDLE")
                tel = {"rms": 0.0, "peak": 0.0, "pitch_hz": 0.0, "pitch_norm": 0.5, "source": "none"}
                if vs is not None and getattr(vs, "telemetry", None) is not None:
                    snap = vs.telemetry.snapshot()
                    tel = {
                        "rms": round(float(snap.rms), 4),
                        "peak": round(float(snap.peak), 4),
                        "pitch_hz": round(float(snap.pitch_hz), 1),
                        "pitch_norm": round(float(snap.pitch_norm), 4),
                        "source": snap.source,
                    }
                self._send_json(
                    200,
                    {
                        "state": state_val,
                        "muted": bool(getattr(vs, "muted", False)) if vs is not None else False,
                        "provider": app_state.hub.brain.provider_name,
                        "model": app_state.config.gemini_model,
                        "supabase_configured": app_state.supabase.is_configured,
                        **tel,
                    },
                    req_id,
                )
                return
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
            if self.path in ("/app", "/classic"):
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

            if self.path == "/api/v1/hub/action":
                act = str(data.get("action", "")).strip().lower()
                if act == "screen_status":
                    self._send_json(200, {"ok": True, **app_state.screen_vision.get_status()}, req_id)
                    return
                if act == "screen_grant_permission":
                    app_state.screen_vision.grant_permission()
                    self._send_json(200, {"ok": True, **app_state.screen_vision.get_status()}, req_id)
                    return
                if act == "screen_revoke_permission":
                    app_state.screen_vision.revoke_permission()
                    self._send_json(200, {"ok": True, **app_state.screen_vision.get_status()}, req_id)
                    return
                if act == "screen_inspect":
                    res = app_state.screen_vision.understand_screen(
                        question=str(data.get("question", "")),
                        external_consent=bool(data.get("external_consent", False)),
                    )
                    code = 200 if res.ok else 403
                    self._send_json(
                        code,
                        {
                            "ok": res.ok,
                            "status": res.status,
                            "inferred_context": res.inferred_context,
                            "unavailable_info": res.unavailable_info,
                            "ocr_available": res.ocr_available,
                            "external_upload_allowed": res.external_upload_allowed,
                            "metadata": (
                                {
                                    "width": res.metadata.width,
                                    "height": res.metadata.height,
                                    "active_window_title": res.metadata.active_window_title,
                                }
                                if res.metadata
                                else None
                            ),
                        },
                        req_id,
                    )
                    return
                if act == "daily_briefing":
                    self._send_json(200, {"ok": True, "briefing": app_state.get_daily_briefing()}, req_id)
                    return
                if act == "file_search":
                    q = str(data.get("query", "")).strip()
                    hits = app_state.file_search.search(q)
                    self._send_json(
                        200,
                        {"ok": True, "results": [{"name": h.name, "extension": h.extension, "size_bytes": h.size_bytes} for h in hits]},
                        req_id,
                    )
                    return
                if act == "research":
                    q = str(data.get("query", "")).strip()
                    res = app_state.web_research.search(q)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "online": False,
                            "status": "offline_no_provider",
                            "results": [{"title": r.title, "url": r.url, "snippet": r.snippet} for r in res],
                        },
                        req_id,
                    )
                    return
                if act == "workflow_list":
                    runs = app_state.workflows.list_runs()
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "workflows": [
                                {"run_id": r.run_id, "name": r.workflow_name, "status": r.status, "pending_action": r.pending_action}
                                for r in runs
                            ],
                        },
                        req_id,
                    )
                    return
                if act == "workflow_status":
                    run_id = int(data.get("run_id", 0))
                    try:
                        r = app_state.workflows.get_run(run_id)
                        self._send_json(
                            200,
                            {
                                "ok": True,
                                "run_id": r.run_id,
                                "name": r.workflow_name,
                                "status": r.status,
                                "pending_action": r.pending_action,
                                "history": r.history,
                            },
                            req_id,
                        )
                    except KeyError as exc:
                        self._send_json(404, {"ok": False, "error": str(exc)}, req_id)
                    return
                if act == "workflow_approve":
                    run_id = int(data.get("run_id", 0))
                    expected_action = str(data.get("expected_action", "")).strip()
                    try:
                        cur = app_state.workflows.get_run(run_id)
                        if cur.status != "AWAITING_APPROVAL":
                            self._send_json(409, {"ok": False, "error": "Workflow not awaiting approval"}, req_id)
                            return
                        if not expected_action or expected_action != cur.pending_action:
                            self._send_json(400, {"ok": False, "error": "expected_action does not match pending step"}, req_id)
                            return
                        r = app_state.workflows.resume(run_id, approved=True)
                        self._send_json(200, {"ok": True, "run_id": r.run_id, "status": r.status, "pending_action": r.pending_action}, req_id)
                    except KeyError as exc:
                        self._send_json(404, {"ok": False, "error": str(exc)}, req_id)
                    return
                if act == "workflow_reject":
                    run_id = int(data.get("run_id", 0))
                    try:
                        r = app_state.workflows.reject(run_id)
                        self._send_json(200, {"ok": True, "run_id": r.run_id, "status": r.status}, req_id)
                    except KeyError as exc:
                        self._send_json(404, {"ok": False, "error": str(exc)}, req_id)
                    except ValueError as exc:
                        self._send_json(409, {"ok": False, "error": str(exc)}, req_id)
                    return
                if act == "workflow_cancel":
                    run_id = int(data.get("run_id", 0))
                    try:
                        run = app_state.workflows.cancel(run_id)
                        self._send_json(200, {"ok": True, "run_id": run.run_id, "status": run.status}, req_id)
                    except KeyError as exc:
                        self._send_json(404, {"ok": False, "error": str(exc)}, req_id)
                    return
                self._send_json(400, {"ok": False, "error": f"Unknown hub action: {act}"}, req_id)
                return

            if self.path == "/api/v1/voice/config":
                vs = app_state.voice_service
                if vs is not None and getattr(vs, "clap_detector", None) is not None:
                    if "clap_enabled" in data:
                        vs.clap_detector.enabled = bool(data["clap_enabled"])
                    if "clap_sensitivity" in data:
                        vs.clap_detector.set_sensitivity(float(data["clap_sensitivity"]))
                if "launch_app" in data:
                    app_key = str(data["launch_app"]).strip().lower()
                    if app_key not in ("chrome", "notepad", "calc", "explorer"):
                        self._send_json(400, {"ok": False, "error": "App not allowlisted"}, req_id)
                        return
                    try:
                        from jarvis.os.windows_control import WindowsControlAgent
                        res = WindowsControlAgent().launch_app(app_key)
                        self._send_json(200, {"ok": True, "app": app_key, "result": res}, req_id)
                        return
                    except Exception as exc:
                        self._send_json(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"}, req_id)
                        return
                clap = getattr(vs, "clap_detector", None) if vs is not None else None
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "clap_enabled": bool(clap.enabled) if clap else False,
                        "clap_sensitivity": round(float(clap.sensitivity), 2) if clap else 0.7,
                    },
                    req_id,
                )
                return

            if self.path == "/api/v1/voice/ask":
                msg = str(data.get("message", "")).strip()
                if not msg:
                    self._send_json(400, {"error": "Empty message"}, req_id)
                    return
                if msg.lower() in ("stop", "jarvis stop", "be quiet", "quiet"):
                    if app_state.voice_service is not None:
                        app_state.voice_service.interrupt()
                    self._send_json(200, {"reply": "Stopped.", "spoke": False}, req_id)
                    return
                from jarvis.vision.screen_vision import format_screen_reply, is_screen_query
                if is_screen_query(msg):
                    sres = app_state.screen_vision.understand_screen(msg, external_consent=False)
                    reply_text = format_screen_reply(sres)
                    spoke = False
                    vs = app_state.voice_service
                    if vs is not None and bool(data.get("speak", True)):
                        threading.Thread(
                            target=lambda t=reply_text: (vs.warm_tts(), vs.speak(t, enable_barge_in=True)),
                            daemon=True,
                        ).start()
                        spoke = True
                    self._send_json(
                        200,
                        {"reply": reply_text, "provider": "local_screen_vision", "language": "english", "spoke": spoke},
                        req_id,
                    )
                    return
                try:
                    reply = asyncio.run(
                        asyncio.wait_for(app_state.hub.brain.respond(msg), timeout=15.0)
                    )
                    reply_text = reply.text.strip()
                    spoke = False
                    vs = app_state.voice_service
                    if vs is None and bool(data.get("speak", True)):
                        from jarvis.voice.hands_free import HandsFreeVoiceService
                        vs = HandsFreeVoiceService()
                        app_state.voice_service = vs
                    if vs is not None and bool(data.get("speak", True)):
                        def _speak_bg(text: str = reply_text) -> None:
                            try:
                                vs.warm_tts()
                                vs.speak(text, enable_barge_in=True)
                            except Exception:
                                pass
                        threading.Thread(target=_speak_bg, daemon=True).start()
                        spoke = True
                    self._send_json(
                        200,
                        {
                            "reply": reply_text,
                            "provider": reply.provider_name,
                            "language": reply.analysis.response_language,
                            "spoke": spoke,
                        },
                        req_id,
                    )
                except Exception as exc:
                    self._send_json(500, {"error": f"{type(exc).__name__}: {exc}"}, req_id)
                return

            if self.path == "/api/v1/voice/control":
                vs = app_state.voice_service
                action = str(data.get("action", "")).strip().lower()
                if action == "mute" and vs is not None:
                    vs.mute()
                    self._send_json(200, {"ok": True, "action": "mute", "state": "MUTED"}, req_id)
                    return
                if action == "unmute" and vs is not None:
                    vs.unmute()
                    self._send_json(200, {"ok": True, "action": "unmute", "state": "IDLE"}, req_id)
                    return
                if action == "interrupt" and vs is not None:
                    vs.interrupt()
                    self._send_json(200, {"ok": True, "action": "interrupt", "state": "INTERRUPTED"}, req_id)
                    return
                self._send_json(200, {"ok": False, "action": action, "reason": "voice_service_unavailable_or_unknown"}, req_id)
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
