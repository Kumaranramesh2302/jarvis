"""Stage 2: Canonical 44-stage JARVIS architecture registry and module contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    package: str
    responsibility: str
    depends_on: Tuple[str, ...]
    lazy_load: bool = True
    cost_tier: str = "free"


CORE_MODULES: Tuple[ModuleSpec, ...] = (
    ModuleSpec("config", "jarvis.core.config", "Env validation and zero-cost defaults", (), lazy_load=False),
    ModuleSpec("memory", "jarvis.memory", "SQLite persistent memory and context", ("config",), lazy_load=False),
    ModuleSpec("ai_brain", "jarvis.intelligence", "Gemini free-tier provider and routing", ("config", "memory"), lazy_load=False),
    ModuleSpec("security", "jarvis.security.permissions", "Least-privilege 7-category permissions", (), lazy_load=False),
    ModuleSpec("tools", "jarvis.assistant.action_engine", "Intent-to-action execution and verification", ("security", "memory")),
    ModuleSpec("automation", "jarvis.automation", "Persistent reminders, tasks, and scheduler", ("memory",)),
    ModuleSpec("os_control", "jarvis.os", "Allowlisted Windows control and Win32 input", ("security",)),
    ModuleSpec("browser", "jarvis.browser.chrome_automation", "Chrome discovery, activation, and CDP probe", ("security",)),
    ModuleSpec("voice", "jarvis.voice.hands_free", "Silence-VAD STT and SAPI TTS with barge-in", ("ai_brain", "tools")),
    ModuleSpec("integrations", "jarvis.integrations.google_oauth", "Minimal-scope Google OAuth adapter", ("security",)),
    ModuleSpec("companion", "jarvis.companion", "Android device pairing and sync bridge", ("security",)),
    ModuleSpec("autonomous", "jarvis.autonomous", "Bounded dev loop and checkpointed queue", ("ai_brain", "tools")),
    ModuleSpec("backend", "jarvis.backend.server", "Zero-dependency REST API and Supabase guard", ("config", "ai_brain", "memory")),
    ModuleSpec("ui_desktop", "jarvis.desktop.desktop_agent", "Low-RAM tkinter holographic orb UI", ("backend", "voice", "tools")),
    ModuleSpec("ui_web", "jarvis.web", "RED x ELECTRIC BLUE web UI and companion preview", ("backend",)),
)

EVENT_TOPICS: Tuple[str, ...] = (
    "voice.state_changed",
    "voice.utterance_received",
    "action.requested",
    "action.completed",
    "memory.updated",
    "reminder.due",
    "provider.quota_exceeded",
)


def module_map() -> Dict[str, ModuleSpec]:
    return {m.name: m for m in CORE_MODULES}


def validate_architecture() -> Dict[str, object]:
    names = {m.name for m in CORE_MODULES}
    missing = {
        m.name: [d for d in m.depends_on if d not in names]
        for m in CORE_MODULES
        if any(d not in names for d in m.depends_on)
    }
    return {
        "valid": not missing,
        "module_count": len(CORE_MODULES),
        "lazy_modules": sum(1 for m in CORE_MODULES if m.lazy_load),
        "missing_dependencies": missing,
    }
