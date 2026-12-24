"""Stage 167: Real Autonomous Action Execution Engine.

Pipeline: UNDERSTAND -> CLASSIFY -> PLAN -> AUTHORIZE -> EXECUTE -> VERIFY -> RESPOND.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.browser.chrome_automation import activate_window, find_windows_by_title
from jarvis.os.gui_input import get_active_window_title, open_notepad_and_type, send_hotkey, send_unicode_text
from jarvis.security.permissions import PermissionManager


@dataclass
class ActionStep:
    tool: str
    permission: str
    params: Dict[str, Any]


@dataclass
class ActionResult:
    handled: bool
    steps_executed: List[Dict[str, Any]] = field(default_factory=list)
    verified: bool = False
    message: str = ""
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ActionExecutionEngine:
    """Routes actionable English/Tamil/Tanglish requests to real, verified local tools."""

    def __init__(
        self,
        coordinator: PersonalAssistantCoordinator,
        permissions: PermissionManager,
        workspace_root: Optional[Path] = None,
    ) -> None:
        self.coordinator = coordinator
        self.permissions = permissions
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.audit_log: List[Dict[str, Any]] = []
        self._last_folder: Optional[Path] = None

    def _safe_path(self, raw_path: str) -> Path:
        p = Path(raw_path)
        resolved = p.resolve() if p.is_absolute() else (self.workspace_root / p).resolve()
        if not str(resolved).startswith(str(self.workspace_root)):
            raise PermissionError(f"Path '{raw_path}' is outside authorized workspace.")
        return resolved

    def plan(self, text: str) -> List[ActionStep]:
        """Classify and decompose natural-language commands into ordered ActionSteps."""
        low = text.lower().strip()
        steps: List[ActionStep] = []

        # Close / Focus / Switch MUST be checked before launch_app so "Close Notepad" never opens another instance.
        m_close = re.search(r"\b(?:close|exit|quit)\s+(?:the\s+)?([a-z0-9 .+-]{2,40})", low)
        m_focus = re.search(r"\b(?:focus|switch\s+to|bring|go\s+back\s+to)\s+(?:the\s+)?([a-z0-9 .+-]{2,40})", low)
        if m_close and not any(k in low for k in ("tab",)):
            target_name = m_close.group(1).strip(" .,!?")
            steps.append(ActionStep(tool="close_window", permission="application", params={"name": target_name}))
            return steps
        if m_focus:
            target_name = m_focus.group(1).strip(" .,!?")
            steps.append(ActionStep(tool="focus_window", permission="application", params={"name": target_name}))
            return steps

        # App launch commands
        for app_key, keywords in (
            ("chrome", ("open chrome", "launch chrome", "chrome open", "chrome browser")),
            ("edge", ("open edge", "launch edge", "edge open")),
            ("notepad", ("open notepad", "launch notepad", "notepad open", "நோட்பேட்")),
            ("calc", ("open calc", "open calculator", "calculator open", "launch calc")),
            ("explorer", ("open explorer", "file explorer", "open file explorer")),
        ):
            if any(k in low for k in keywords):
                steps.append(ActionStep(tool="launch_app", permission="application", params={"app": app_key}))

        # Create folder (English & Tanglish: "Desktop-la JarvisTest folder create pannu")
        m_dir_en = re.search(r"(?:create|make)\s+(?:a\s+)?folder\s+(?:called\s+|named\s+)?([A-Za-z0-9_\-./\\]+)", text, re.IGNORECASE)
        m_dir_ta = re.search(r"([A-Za-z0-9_\-]+)\s+folder\s+(?:create|make)", text, re.IGNORECASE)
        if m_dir_en:
            steps.append(ActionStep(tool="create_folder", permission="file", params={"path": m_dir_en.group(1)}))
        elif m_dir_ta:
            folder_name = m_dir_ta.group(1)
            steps.append(ActionStep(tool="create_folder", permission="file", params={"path": folder_name}))

        # Create & write file (Tanglish: "Andha folder-kulla notes.txt create panni test complete nu write pannu")
        m_file_ta = re.search(
            r"([A-Za-z0-9_.\-]+\.[A-Za-z0-9]+)\s+create\s+panni\s+(.+?)\s+nu\s+write\s+pannu",
            text,
            re.IGNORECASE,
        )
        if m_file_ta:
            fname = m_file_ta.group(1)
            body = m_file_ta.group(2).strip()
            rel = str((self._last_folder / fname) if ("andha folder" in low and self._last_folder) else fname)
            steps.append(ActionStep(tool="write_file", permission="file", params={"path": rel, "content": body}))

        # Notepad + English/Tanglish typing via native Win32 SendInput
        m_type_open = re.search(
            r"(?:notepad\s+open\s+panni\s+(.+?)\s+nu\s+type\s+pannu|open\s+notepad\s+and\s+(?:type|write)\s+(.+?)$)",
            text,
            re.IGNORECASE,
        )
        m_type_active = re.search(r"notepad-la\s+(.+?)\s+nu\s+type\s+pannu", text, re.IGNORECASE)
        m_type_en = re.search(r"\b(?:type|write)\s+(.+?)$", text, re.IGNORECASE)
        if m_type_open:
            typed_open = (m_type_open.group(1) or m_type_open.group(2) or "").strip(" .")
            steps.append(
                ActionStep(
                    tool="notepad_type",
                    permission="input",
                    params={"text": typed_open},
                )
            )
            steps = [s for s in steps if not (s.tool == "launch_app" and s.params.get("app") == "notepad")]
        elif m_type_active:
            steps.append(
                ActionStep(
                    tool="type_active",
                    permission="input",
                    params={"text": m_type_active.group(1).strip()},
                )
            )
        elif m_type_en and "type pannu" not in low:
            typed_text = m_type_en.group(1).strip(" .")
            if typed_text:
                steps.append(
                    ActionStep(
                        tool="type_active",
                        permission="input",
                        params={"text": typed_text},
                    )
                )

        # Destructive delete (must always go through approval gate)
        m_del = re.search(r"delete\s+(?:file\s+)?([A-Za-z0-9_\-./\\]+)", text, re.IGNORECASE)
        if m_del:
            steps.append(ActionStep(tool="delete_file", permission="file", params={"path": m_del.group(1)}))

        # File search
        m_find = re.search(r"find\s+(?:my\s+)?\*?(\.[a-z0-9]+)\s+files?", low)
        if m_find:
            steps.append(ActionStep(tool="search_files", permission="file", params={"pattern": f"*{m_find.group(1)}"}))

        # Browser search / Gemini web (supports "search pannu" and Tamil "thedu")
        m_chrome_open_search = re.search(
            r"chrome\s+open\s+panni\s+(.+?)\s+(?:nu\s+)?(?:search\s+pannu|thedu)",
            text,
            re.IGNORECASE,
        )
        m_chrome_la_search = re.search(
            r"chrome-la\s+(.+?)\s+(?:nu\s+)?(?:search\s+pannu|thedu)",
            text,
            re.IGNORECASE,
        )
        if any(k in low for k in ("open gemini", "open google pro", "google gemini open")):
            steps.append(ActionStep(tool="open_url", permission="browser", params={"url": "https://gemini.google.com"}))
        elif any(k in low for k in ("back po", "go back", "previous page")):
            steps.append(ActionStep(tool="browser_back", permission="input", params={}))
        elif any(k in low for k in ("first result", "second result")) and ("open" in low or "click" in low):
            steps.append(ActionStep(tool="dom_click_unsupported", permission="browser", params={}))
        elif "indha page-la enna irukku" in low or "summarize this page" in low:
            steps.append(ActionStep(tool="dom_read_unsupported", permission="browser", params={}))
        elif m_chrome_open_search or m_chrome_la_search:
            query = (m_chrome_open_search or m_chrome_la_search).group(1).strip(" .")
            steps = [s for s in steps if not (s.tool == "launch_app" and s.params.get("app") == "chrome")]
            steps.append(ActionStep(tool="search_google", permission="browser", params={"query": query}))
        elif re.search(r"\bsearch\s+for\s+(.+?)$", text, re.IGNORECASE):
            query = re.search(r"\bsearch\s+for\s+(.+?)$", text, re.IGNORECASE).group(1).strip(" .?!")  # type: ignore[union-attr]
            steps.append(ActionStep(tool="search_google", permission="browser", params={"query": query}))
        elif any(k in low for k in ("google search", "search google", "google-la", "browser search", "chrome-la")):
            query = re.sub(
                r"(?i)(search google for|google search|google-la|chrome-la|browser search|search pannu|thedu|pannu|\bnu\b)",
                "",
                text,
            ).strip(" .")
            steps.append(ActionStep(tool="search_google", permission="browser", params={"query": query or text}))

        # System info
        if any(k in low for k in ("ram", "battery", "disk", "system stats", "system info", "memory usage")):
            steps.append(ActionStep(tool="get_system_stats", permission="system", params={}))

        # Reminder
        if any(k in low for k in ("remind me", "create reminder", "set reminder", "reminder")):
            m_min = re.search(r"(\d+)\s*(?:min|minute)", low)
            mins = int(m_min.group(1)) if m_min else 10
            steps.append(ActionStep(tool="create_reminder", permission="system", params={"message": text.strip(), "minutes": mins}))

        # Task
        m_task = re.search(r"(?:add|create)\s+task\s+(.+)", text, re.IGNORECASE)
        if m_task:
            steps.append(ActionStep(tool="add_task", permission="system", params={"title": m_task.group(1).strip()}))

        return steps

    def execute(self, text: str) -> ActionResult:
        """Execute planned real tool steps, authorize each, verify result, and log."""
        steps = self.plan(text)
        if not steps:
            return ActionResult(handled=False, verified=False, message="")

        executed_steps: List[Dict[str, Any]] = []
        all_ok = True
        messages: List[str] = []
        first_err: Optional[str] = None

        for step in steps:
            if not self.permissions.is_allowed(step.permission):
                err = f"Permission '{step.permission}' denied for {step.tool}."
                executed_steps.append({"tool": step.tool, "ok": False, "error": err})
                self.audit_log.append({"tool": step.tool, "ok": False, "error": err})
                all_ok = False
                first_err = first_err or err
                messages.append(err)
                continue

            try:
                if step.tool == "close_window":
                    from jarvis.os.universal_window import close_application
                    res = close_application(step.params["name"])
                    ok = bool(res.get("ok"))
                    msg = f"Closed {res.get('title')}." if ok else str(res.get("reason"))
                elif step.tool == "focus_window":
                    from jarvis.os.universal_window import focus_application
                    res = focus_application(step.params["name"])
                    ok = bool(res.get("ok"))
                    msg = f"Switched to {res.get('title')}." if ok else str(res.get("reason"))
                elif step.tool == "launch_app":
                    if step.params["app"] == "chrome":
                        res = self.coordinator.browser.open_chrome()
                        ok = bool(res.get("opened"))
                        msg = (
                            "Activated existing Chrome window."
                            if res.get("action") == "activated_existing"
                            else (f"Opened chrome (PID {res.get('pid')})." if ok else f"Failed to open chrome: {res.get('reason')}")
                        )
                    else:
                        res = self.coordinator.windows.launch_app(step.params["app"])
                        ok = bool(res.get("launched"))
                        msg = f"Opened {step.params['app']} (PID {res.get('pid')})." if ok else f"Failed to open {step.params['app']}: {res.get('reason')}"
                elif step.tool == "browser_back":
                    wins = find_windows_by_title("Google Chrome")
                    if not wins or not activate_window(wins[0]["hwnd"]):
                        res = {"navigated": False, "reason": "Visible Chrome window not focused."}
                        ok = False
                        msg = res["reason"]
                    else:
                        hk = send_hotkey([0x12, 0x25])  # Alt + Left
                        ok = bool(hk.get("sent"))
                        res = hk
                        msg = "Navigated back in Chrome." if ok else "Failed to send Alt+Left."
                elif step.tool == "dom_read_unsupported":
                    res = {"supported": False, "reason": "Reading page DOM content requires CDP/Playwright (not enabled on default Chrome profile)."}
                    ok = False
                    msg = res["reason"]
                elif step.tool == "dom_click_unsupported":
                    res = {"supported": False, "reason": "Clicking search results requires CDP/Playwright DOM control (not enabled on default Chrome profile)."}
                    ok = False
                    msg = res["reason"]
                elif step.tool == "create_folder":
                    target_dir = self._safe_path(step.params["path"])
                    res = self.coordinator.windows.create_folder(target_dir)
                    ok = bool(res.get("created"))
                    if ok:
                        self._last_folder = target_dir
                    msg = f"Created folder {res.get('path')}." if ok else "Folder creation failed."
                elif step.tool == "write_file":
                    target_file = self._safe_path(step.params["path"])
                    res = self.coordinator.windows.write_text_file(target_file, step.params["content"])
                    ok = bool(res.get("written"))
                    msg = f"Wrote {res.get('bytes')} bytes to {res.get('path')}." if ok else "File write failed."
                elif step.tool == "notepad_type":
                    res = open_notepad_and_type(step.params["text"])
                    ok = bool(res.get("typed"))
                    msg = (
                        f"Opened Notepad (PID {res.get('pid')}) and typed {res.get('chars_sent')} chars into '{res.get('target_window')}'."
                        if ok
                        else f"Notepad launch/type incomplete: {res.get('reason')}"
                    )
                elif step.tool == "type_active":
                    res = send_unicode_text(step.params["text"])
                    ok = bool(res.get("typed"))
                    msg = f"Typed {res.get('chars_sent')} chars into '{res.get('target_window')}'." if ok else f"Typing failed: {res.get('reason')}"
                elif step.tool == "delete_file":
                    res = self.coordinator.windows.delete_file(self._safe_path(step.params["path"]))
                    ok = bool(res.get("deleted"))
                    msg = f"Deleted {step.params['path']}." if ok else f"Delete blocked: {res.get('reason')}"
                elif step.tool == "search_files":
                    res = self.coordinator.windows.search_files(self.workspace_root, step.params["pattern"])
                    ok = True
                    msg = f"Found {res['found']} matching file(s)."
                elif step.tool == "open_url":
                    res = self.coordinator.browser.open_url(step.params["url"])
                    ok = bool(res.get("opened"))
                    msg = f"Opened {res.get('url')}."
                elif step.tool == "search_google":
                    query = step.params["query"]
                    url = self.coordinator.browser.build_search_url(query)
                    open_res = self.coordinator.browser.open_url(url)
                    wins = find_windows_by_title("Google Chrome")
                    activated = activate_window(wins[0]["hwnd"]) if wins else False
                    chrome_running = True if wins else bool(self.coordinator.windows.is_app_running("chrome").get("running"))
                    res = {
                        "query": query,
                        "url": url,
                        "opened": open_res.get("opened"),
                        "chrome_running": chrome_running,
                        "chrome_window_found": bool(wins),
                        "window_activated": activated,
                        "active_window": get_active_window_title(),
                    }
                    ok = bool(open_res.get("opened"))
                    if ok and chrome_running and wins:
                        msg = f"{query} search panniten. Results screen-la visible-ah irukku."
                    elif ok:
                        msg = f"Opened Google search for {query} in browser: {url} (chrome_running={chrome_running}, window_visible={bool(wins)})."
                    else:
                        msg = f"Failed to open Chrome search for {query}: {open_res.get('reason')}"
                elif step.tool == "get_system_stats":
                    res = self.coordinator.windows.get_system_stats()
                    ok = True
                    msg = f"RAM {res['ram_used_percent']}% used ({res['ram_avail_gb']} GB free), C: {res['disk_c_free_gb']} GB free."
                elif step.tool == "create_reminder":
                    res = self.coordinator.create_reminder_in_minutes(step.params["message"], step.params["minutes"])
                    ok = bool(res.get("id"))
                    msg = f"Reminder #{res.get('id')} saved for {step.params['minutes']} min from now."
                elif step.tool == "add_task":
                    res = self.coordinator.add_task(step.params["title"])
                    ok = bool(res.get("id"))
                    msg = f"Task #{res.get('id')} added: {res.get('title')}."
                else:
                    res = {"reason": f"Unsupported tool: {step.tool}"}
                    ok = False
                    msg = res["reason"]
            except Exception as exc:
                res = {"error": str(exc)}
                ok = False
                msg = f"Action {step.tool} failed: {exc}"

            executed_steps.append({"tool": step.tool, "ok": ok, "result": res})
            self.audit_log.append({"tool": step.tool, "ok": ok})
            if not ok:
                all_ok = False
                first_err = first_err or msg
            messages.append(msg)

        return ActionResult(
            handled=True,
            steps_executed=executed_steps,
            verified=all_ok,
            message=" ".join(messages),
            error=first_err,
        )
