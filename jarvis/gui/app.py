"""Optional Tkinter Desktop GUI wrapping UnifiedDesktopController."""

from __future__ import annotations

import asyncio
from typing import Optional

from jarvis.automation.scheduler import PersistentScheduler, ReminderStatus
from jarvis.core.brain import JarvisBrain
from jarvis.interface.unified_desktop import UnifiedDesktopController
from jarvis.multimodal.multimodal_engine import MultimodalEngine
from jarvis.plugins.plugin_manager import PluginManager


class GUIUnavailableError(RuntimeError):
    """Raised when tkinter or a display server is unavailable."""


class JarvisGUIApp:
    """Dark-themed lightweight Desktop GUI sharing one JARVIS context."""

    def __init__(
        self,
        controller: UnifiedDesktopController,
        brain: JarvisBrain,
        scheduler: PersistentScheduler,
        plugin_manager: PluginManager,
    ) -> None:
        self.controller = controller
        self.brain = brain
        self.scheduler = scheduler
        self.plugin_manager = plugin_manager
        self.multimodal = MultimodalEngine()
        self._root = None

    def get_dashboard_state(self) -> dict[str, str]:
        """Return live application state for dashboard rendering and testing."""
        pending_rems = len(self.scheduler.list_reminders(status=ReminderStatus.PENDING))
        plugins = self.plugin_manager.registry.list_plugins()
        enabled_plugins = sum(1 for p in plugins if p.enabled)
        return {
            "mode": self.controller.mode,
            "provider": self.brain.provider_name,
            "pending_reminders": str(pending_rems),
            "plugins_enabled": f"{enabled_plugins}/{len(plugins)}",
            "running": str(self.controller.is_running),
        }

    def send_chat(self, text: str) -> str:
        """Send a chat message through the shared JarvisBrain."""
        reply = asyncio.run(self.brain.respond(text))
        return reply.text

    def build_window(self) -> object:
        """Construct the tkinter window (raises GUIUnavailableError if headless)."""
        try:
            import tkinter as tk
            from tkinter import ttk
        except ImportError as exc:
            raise GUIUnavailableError("tkinter is not installed.") from exc

        try:
            root = tk.Tk()
        except Exception as exc:
            raise GUIUnavailableError(f"Cannot open GUI window: {exc}") from exc

        root.title("JARVIS — Desktop Assistant")
        root.geometry("820x560")
        root.configure(bg="#121417")
        self._root = root

        header = tk.Label(
            root,
            text="JARVIS — Stage 8 Unified Desktop",
            bg="#121417",
            fg="#E5E9F0",
            font=("Segoe UI", 13, "bold"),
        )
        header.pack(pady=8)

        state = self.get_dashboard_state()
        status_lbl = tk.Label(
            root,
            text=(
                f"Mode: {state['mode']} | Provider: {state['provider']} | "
                f"Reminders: {state['pending_reminders']} | Plugins: {state['plugins_enabled']}"
            ),
            bg="#1C2026",
            fg="#88C0D0",
            font=("Segoe UI", 10),
        )
        status_lbl.pack(fill="x", padx=12, pady=4)
        return root

    def close(self) -> None:
        if self._root is not None:
            try:
                self._root.destroy()
            except Exception:
                pass
            self._root = None
