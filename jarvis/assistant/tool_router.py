"""Conversational Tool Router for English, Tamil, and Tanglish PC/Browser commands."""

from __future__ import annotations

from typing import Any, Dict

from jarvis.assistant.coordinator import PersonalAssistantCoordinator
from jarvis.security.permissions import PermissionManager


def route_natural_command(
    text: str,
    coordinator: PersonalAssistantCoordinator,
    perms: PermissionManager,
) -> Dict[str, Any]:
    """Route natural-language English/Tamil/Tanglish commands to real tools."""
    low = text.lower()
    if any(k in low for k in ("ram", "battery", "system", "disk", "memory", "நினைவகம்")):
        if not perms.is_allowed("system"):
            return {"executed": False, "reason": "Permission 'system' denied."}
        return {"executed": True, "tool": "get_system_stats", "result": coordinator.windows.get_system_stats()}

    if any(k in low for k in ("open google pro", "open gemini", "google gemini open", "gemini open")):
        if not perms.is_allowed("browser"):
            return {"executed": False, "reason": "Permission 'browser' denied."}
        return {"executed": True, "tool": "open_url", "result": coordinator.browser.open_url("https://gemini.google.com")}

    for service_url, keywords in (
        ("https://drive.google.com", ("drive", "google drive")),
        ("https://docs.google.com", ("google doc", "docs")),
        ("https://mail.google.com", ("gmail", "check my mail")),
        ("https://calendar.google.com", ("calendar", "calendar event")),
    ):
        if any(k in low for k in keywords):
            if not perms.is_allowed("browser"):
                return {"executed": False, "reason": "Permission 'browser' denied."}
            return {"executed": True, "tool": "open_url", "result": coordinator.browser.open_url(service_url)}

    for app_key, keywords in (
        ("edge", ("open edge", "launch edge")),
        ("notepad", ("notepad", "open notepad", "நோட்பேட்")),
        ("calc", ("calculator", "open calc", "launch calc")),
        ("explorer", ("file explorer", "open explorer")),
    ):
        if any(k in low for k in keywords):
            if not perms.is_allowed("application"):
                return {"executed": False, "reason": "Permission 'application' denied."}
            return {"executed": True, "tool": "launch_app", "result": coordinator.windows.launch_app(app_key)}

    if any(k in low for k in ("open chrome", "launch chrome", "chrome open", "chrome browser")):
        if not perms.is_allowed("application"):
            return {"executed": False, "reason": "Permission 'application' denied."}
        return {"executed": True, "tool": "open_chrome", "result": coordinator.browser.open_chrome()}

    if any(k in low for k in ("chrome", "browser", "search", "தேடு")):
        if not perms.is_allowed("browser"):
            return {"executed": False, "reason": "Permission 'browser' denied."}
        return {"executed": True, "tool": "build_search_url", "result": coordinator.browser.build_search_url(text)}

    if any(k in low for k in ("notepad", "open notepad", "நோட்பேட்")):
        if not perms.is_allowed("application"):
            return {"executed": False, "reason": "Permission 'application' denied."}
        return {"executed": True, "tool": "launch_app", "result": coordinator.windows.launch_app("notepad")}

    return {"executed": False, "tool": None, "reason": "No local tool matched; route to Gemini chat."}
