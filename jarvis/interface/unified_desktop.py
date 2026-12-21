"""Unified Desktop, Tray, Voice, and Text controller for JARVIS (Stage 6)."""

from __future__ import annotations

from typing import List, Optional

from jarvis.automation.scheduler import PersistentScheduler, Reminder, ReminderStatus
from jarvis.core.brain import JarvisBrain
from jarvis.voice.conversation_loop import VoiceConversationLoop


class UnifiedDesktopController:
    """Connects Text CLI, Voice UI, Tray actions, and PersistentScheduler on one shared context."""

    TRAY_OPTIONS = (
        "Open Jarvis",
        "Pause Listening",
        "Resume Listening",
        "View Reminders",
        "Exit",
    )

    def __init__(
        self,
        brain: JarvisBrain,
        scheduler: PersistentScheduler,
        voice_loop: Optional[VoiceConversationLoop] = None,
    ) -> None:
        self._brain = brain
        self._scheduler = scheduler
        self._voice_loop = voice_loop
        self._mode: str = "text"
        self._is_running: bool = True

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def is_running(self) -> bool:
        return self._is_running

    def switch_mode(self, mode: str) -> str:
        normalized = mode.strip().lower()
        if normalized not in ("text", "voice"):
            raise ValueError("Mode must be 'text' or 'voice'.")
        self._mode = normalized
        return self._mode

    def handle_tray_action(self, option: str) -> str:
        if option == "Open Jarvis":
            return f"JARVIS active in {self._mode} mode."
        if option == "Pause Listening":
            if self._voice_loop is not None:
                self._voice_loop.mute()
            return "Listening paused (microphone muted)."
        if option == "Resume Listening":
            if self._voice_loop is not None:
                self._voice_loop.unmute()
            return "Listening resumed."
        if option == "View Reminders":
            rems: List[Reminder] = self._scheduler.list_reminders(
                status=ReminderStatus.PENDING
            )
            if not rems:
                return "No pending reminders."
            return "\n".join(f"#{r.id} [{r.due_at.isoformat()}]: {r.message}" for r in rems)
        if option == "Exit":
            self._is_running = False
            return "Shutting down JARVIS safely."
        raise ValueError(f"Unknown tray option: {option}")

    async def shutdown(self) -> None:
        self._is_running = False
        await self._scheduler.stop_background()
        if self._voice_loop is not None:
            await self._voice_loop.stop()
